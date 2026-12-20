# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Manuel Sorrentino

"""Buy or rent in Rome: reproduce the tables of the working paper.

Python 3.10+ standard library only. Input: the quotation CSV of the public
dataset "Rome Real Estate Prices by OMI Zone (2026 H1)", version 1
(https://www.kaggle.com/datasets/manuelsorrentino/rome-real-estate-prices-by-omi-zone-2026-h1).
Results are printed as JSON.

Source: Agenzia Entrate - OMI. Derived calculations: Manuel Sorrentino.
"""
import argparse
import csv
import hashlib
import json
import math
from dataclasses import dataclass, replace, asdict
from pathlib import Path
from statistics import mean, median, quantiles

BANDS = {"B": "Centrale", "C": "Semicentrale", "D": "Periferica",
         "E": "Suburbana", "R": "Rurale"}
COLUMNS = ("sale_eur_m2_min", "sale_eur_m2_max",
           "rent_eur_m2_month_min", "rent_eur_m2_month_max")
CSV = "rome_omi_quotations_2026h1.csv"
HORIZON_MAX = 30
EXAMPLES = ("B31", "C7", "C11", "E79")


@dataclass(frozen=True)
class Params:
    area_m2: float = 70.0          # dwelling size used for euro amounts
    ltv: float = 0.80              # loan-to-value at purchase
    mortgage_rate: float = 0.0367  # ABI, new house-purchase loans, Oct 2026
    mortgage_years: int = 25
    mortgage_fixed_costs: float = 1500.0   # appraisal, fees, notary for the loan
    substitute_tax: float = 0.0025         # imposta sostitutiva, first home
    cadastral_ratio: float = 0.35  # cadastral value / market value (assumption)
    registry_rate: float = 0.02    # imposta di registro, first home
    registry_min: float = 1000.0
    fixed_taxes: float = 100.0     # ipotecaria + catastale, 50 + 50
    notary_purchase: float = 2500.0
    agency_buy: float = 0.0366     # 3% + VAT 22%
    agency_sell: float = 0.0366
    maintenance: float = 0.010     # share of current value per year
    deduction_rate: float = 0.19   # IRPEF deduction on mortgage interest
    deduction_cap: float = 4000.0  # interest eligible per year
    price_growth: float = 0.02     # nominal house-price growth per year
    rent_growth: float = 0.02      # nominal rent growth per year
    invest_return: float = 0.0355  # 10-year BTP, net of 12.5% tax
    agency_rent: float = 0.122     # 10% + VAT of first-year rent


def load_zones(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        raw = list(csv.DictReader(stream))
    zones = {}
    for row in raw:
        if (row["semester"] != "2026H1"
                or row["property_type"] != "Abitazioni civili"
                or row["condition"] != "NORMALE"):
            continue
        values = [float(row[c]) if row[c].strip() else math.nan for c in COLUMNS]
        p_lo, p_hi, r_lo, r_hi = values
        if (not all(math.isfinite(v) and v > 0 for v in values)
                or p_lo > p_hi or r_lo > r_hi):
            continue
        code = row["zone_code"]
        if code in zones:
            raise ValueError(f"Duplicate eligible zone: {code}")
        zones[code] = {"code": code, "band": row["fascia"],
                       "name": row["zone_name"],
                       "price": (p_lo + p_hi) / 2, "rent": (r_lo + r_hi) / 2}
    return zones


def payment(principal, annual_rate, years):
    i, n = annual_rate / 12, years * 12
    return principal * i / (1 - (1 + i) ** -n) if i else principal / n


def purchase_costs(value, loan, p):
    registry = max(p.registry_rate * p.cadastral_ratio * value, p.registry_min)
    return (registry + p.fixed_taxes + p.notary_purchase
            + p.agency_buy * value
            + p.mortgage_fixed_costs + p.substitute_tax * loan)


def simulate(price_m2, rent_m2, p, horizon_max=HORIZON_MAX):
    """Year-by-year wealth gap (owner minus renter) as a share of price."""
    value0 = price_m2 * p.area_m2
    loan = p.ltv * value0
    upfront = (1 - p.ltv) * value0 + purchase_costs(value0, loan, p)
    monthly = payment(loan, p.mortgage_rate, p.mortgage_years)
    rent0 = 12 * rent_m2 * p.area_m2
    balance = loan
    owner_acc = 0.0
    renter_acc = upfront - p.agency_rent * rent0
    gaps = []
    for year in range(1, horizon_max + 1):
        value_start = value0 * (1 + p.price_growth) ** (year - 1)
        interest = paid = 0.0
        if year <= p.mortgage_years:
            for _ in range(12):
                i_m = balance * p.mortgage_rate / 12
                interest += i_m
                balance -= monthly - i_m
                paid += monthly
            balance = max(balance, 0.0)
        relief = p.deduction_rate * min(interest, p.deduction_cap)
        owner_out = paid + p.maintenance * value_start - relief
        renter_out = rent0 * (1 + p.rent_growth) ** (year - 1)
        owner_acc *= 1 + p.invest_return
        renter_acc *= 1 + p.invest_return
        diff = owner_out - renter_out
        if diff > 0:
            renter_acc += diff
        else:
            owner_acc -= diff
        value_end = value0 * (1 + p.price_growth) ** year
        owner = value_end * (1 - p.agency_sell) - balance + owner_acc
        gaps.append((owner - renter_acc) / value0)
    return gaps, {"value": value0, "loan": loan, "upfront": upfront,
                  "monthly_payment": monthly, "rent_year1": rent0}


def breakeven(gaps):
    for year, gap in enumerate(gaps, start=1):
        if gap >= 0:
            return year
    return None


def user_cost(price_m2, p):
    """First-year cost of owning per euro of value, before transaction costs."""
    value = price_m2 * p.area_m2
    loan = p.ltv * value
    interest = loan * p.mortgage_rate
    relief = p.deduction_rate * min(interest, p.deduction_cap)
    return ((1 - p.ltv) * p.invest_return + p.ltv * p.mortgage_rate
            - relief / value + p.maintenance - p.price_growth)


def zone_result(z, p):
    gaps, money = simulate(z["price"], z["rent"], p)
    be = breakeven(gaps)
    return {"code": z["code"], "band": z["band"], "name": z["name"],
            "price": z["price"], "rent": z["rent"],
            "rent_yield": 12 * z["rent"] / z["price"],
            "price_to_rent": z["price"] / (12 * z["rent"]),
            "user_cost": user_cost(z["price"], p),
            "breakeven": be, "gap10": gaps[9], "gap20": gaps[19],
            **money}


def be_value(be):
    return be if be is not None else HORIZON_MAX + 1


def describe(rows):
    bes = [be_value(r["breakeven"]) for r in rows]
    return {
        "n": len(rows),
        "price": median(r["price"] for r in rows),
        "rent": median(r["rent"] for r in rows),
        "price_to_rent": median(r["price_to_rent"] for r in rows),
        "rent_yield": median(r["rent_yield"] for r in rows),
        "user_cost": median(r["user_cost"] for r in rows),
        "breakeven_median": median(bes),
        "never_within_30": sum(r["breakeven"] is None for r in rows),
        "within_10": sum(1 for b in bes if b <= 10),
        "gap10_median": median(r["gap10"] for r in rows),
    }


def classes(rows):
    edges = ((1, 5), (6, 10), (11, 15), (16, 20), (21, 30))
    out = {f"{a}-{b}": sum(a <= be_value(r["breakeven"]) <= b for r in rows)
           for a, b in edges}
    out[">30"] = sum(r["breakeven"] is None for r in rows)
    return out


def run_case(zones, p):
    rows = [zone_result(z, p) for z in zones.values()]
    return rows, describe(rows)


def run(csv_path):
    zones = load_zones(csv_path)
    base = Params()
    rows, summary = run_case(zones, base)
    bands = {b: describe([r for r in rows if r["band"] == b]) for b in BANDS
             if any(r["band"] == b for r in rows)}
    scenarios = {}
    grid = {
        "price_growth": (0.0, 0.01, 0.02, 0.03),
        "mortgage_rate": (0.0317, 0.0367, 0.0467),
        "ltv": (0.6, 0.8),
        "maintenance": (0.005, 0.010, 0.015),
        "rent_growth": (0.01, 0.02, 0.03),
        "invest_return": (0.025, 0.0355, 0.045),
        "cadastral_ratio": (0.2, 0.35, 0.5),
    }
    for field, values in grid.items():
        scenarios[field] = {
            str(v): describe([zone_result(z, replace(base, **{field: v}))
                              for z in zones.values()])
            for v in values}
    combined = {
        "flat_prices": replace(base, price_growth=0.0),
        "stress": replace(base, price_growth=0.0, mortgage_rate=0.0467,
                          maintenance=0.015),
    }
    for key, params in combined.items():
        case_rows, scenarios[key] = run_case(zones, params)
        scenarios[key]["classes"] = classes(case_rows)
        scenarios[key]["bands"] = {
            b: describe([r for r in case_rows if r["band"] == b])
            for b in BANDS if any(r["band"] == b for r in case_rows)}
        scenarios[key]["breakeven_by_zone"] = {
            r["code"]: r["breakeven"] for r in case_rows}
    return {
        "input_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "params": asdict(base),
        "all": summary,
        "bands": bands,
        "breakeven_classes": classes(rows),
        "scenarios": scenarios,
        "examples": {k: next(r for r in rows if r["code"] == k)
                     for k in EXAMPLES if k in zones},
        "example_paths": {k: simulate(zones[k]["price"], zones[k]["rent"],
                                      base)[0]
                          for k in EXAMPLES if k in zones},
        "zones": {r["code"]: r for r in rows},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.data_dir / CSV), indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
