# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Manuel Sorrentino

"""Net rental return vs BTP in Rome: reproduce the tables of the working paper.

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
from statistics import median

BANDS = {"B": "Centrale", "C": "Semicentrale", "D": "Periferica",
         "E": "Suburbana", "R": "Rurale"}
COLUMNS = ("sale_eur_m2_min", "sale_eur_m2_max",
           "rent_eur_m2_month_min", "rent_eur_m2_month_max")
CSV = "rome_omi_quotations_2026h1.csv"
EXAMPLES = ("B31", "C7", "C11", "E79")


@dataclass(frozen=True)
class Params:
    area_m2: float = 70.0
    holding_years: int = 10
    # purchase of a second home from a private seller
    cadastral_ratio: float = 0.35     # (rendita x 1.05 x 110) / market value
    registry_rate: float = 0.09       # imposta di registro, not first home
    registry_min: float = 1000.0
    fixed_taxes: float = 100.0        # ipotecaria + catastale, 50 + 50
    notary_purchase: float = 2500.0
    agency_buy: float = 0.0366        # 3% + VAT
    agency_sell: float = 0.0366
    # operation
    vacancy_months: float = 1.0
    maintenance: float = 0.010        # share of current value per year
    imu_rate: float = 0.0114          # Roma, other dwellings (11.4 per mille)
    imu_reduction: float = 0.0        # 0.25 for canone concordato
    rent_tax: float = 0.21            # cedolare secca, canone libero
    price_growth: float = 0.02
    rent_growth: float = 0.02
    btp_net: float = 0.0355           # 10-year BTP, net of 12.5% tax
    # optional leverage
    ltv: float = 0.0
    mortgage_rate: float = 0.0367
    mortgage_years: int = 25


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


def imu_base(value, p):
    # rendita x 1.05 = cadastral_ratio * value / 110; IMU multiplier 160
    return p.cadastral_ratio * value / 110 * 160


def purchase_costs(value, p):
    registry_base = p.cadastral_ratio * value / 110 * 120
    return (max(p.registry_rate * registry_base, p.registry_min)
            + p.fixed_taxes + p.notary_purchase + p.agency_buy * value)


def irr(flows, lo=-0.99, hi=1.0):
    def npv(r):
        return sum(f / (1 + r) ** t for t, f in enumerate(flows))
    f_lo, f_hi = npv(lo), npv(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid)
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def annuity(principal, rate, years):
    i, n = rate / 12, years * 12
    return principal * i / (1 - (1 + i) ** -n) if i else principal / n


def cash_flows(price_m2, rent_m2, p):
    value0 = price_m2 * p.area_m2
    costs0 = purchase_costs(value0, p)
    loan = p.ltv * value0
    flows = [-(value0 + costs0 - loan)]
    balance = loan
    monthly = annuity(loan, p.mortgage_rate, p.mortgage_years) if loan else 0
    for year in range(1, p.holding_years + 1):
        value = value0 * (1 + p.price_growth) ** (year - 1)
        rent = (12 * rent_m2 * p.area_m2 * (1 + p.rent_growth) ** (year - 1)
                * (12 - p.vacancy_months) / 12)
        imu = p.imu_rate * imu_base(value0, p) * (1 - p.imu_reduction)
        net = rent * (1 - p.rent_tax) - p.maintenance * value - imu
        debt = 0.0
        if loan:
            for _ in range(12):
                interest = balance * p.mortgage_rate / 12
                balance -= monthly - interest
                debt += monthly
        flow = net - debt
        if year == p.holding_years:
            sale = value0 * (1 + p.price_growth) ** year
            flow += sale * (1 - p.agency_sell) - max(balance, 0.0)
        flows.append(flow)
    return flows, value0, costs0


def zone_result(z, p):
    flows, value0, costs0 = cash_flows(z["price"], z["rent"], p)
    gross = 12 * z["rent"] / z["price"]
    # first-year net income (no sale) on total outlay
    rent1 = 12 * z["rent"] * p.area_m2 * (12 - p.vacancy_months) / 12
    imu = p.imu_rate * imu_base(value0, p) * (1 - p.imu_reduction)
    income1 = rent1 * (1 - p.rent_tax) - p.maintenance * value0 - imu
    r = irr(flows)
    return {
        "code": z["code"], "band": z["band"], "name": z["name"],
        "price": z["price"], "rent": z["rent"], "gross_yield": gross,
        "value": value0, "purchase_costs": costs0,
        "net_income_yield": income1 / (value0 + costs0),
        "imu_share_of_rent": imu / (12 * z["rent"] * p.area_m2),
        "irr": r, "spread": None if r is None else r - p.btp_net,
        "beats_btp": r is not None and r >= p.btp_net,
    }


def solve(fn, lo, hi, target=0.0, steps=80):
    f_lo, f_hi = fn(lo) - target, fn(hi) - target
    if f_lo * f_hi > 0:
        return None
    for _ in range(steps):
        mid = (lo + hi) / 2
        f_mid = fn(mid) - target
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def breakeven_growth(z, p):
    """Annual price growth at which the 10-year IRR equals the BTP."""
    return solve(lambda g: irr(cash_flows(z["price"], z["rent"],
                                          replace(p, price_growth=g))[0])
                 or -1, -0.05, 0.10, p.btp_net)


def required_discount(z, p):
    """Discount on the OMI midpoint price that makes the IRR equal the BTP."""
    def f(d):
        return irr(cash_flows(z["price"] * (1 - d), z["rent"], p)[0]) or -1
    return solve(f, -0.5, 0.9, p.btp_net)


def describe(rows):
    irrs = [r["irr"] for r in rows if r["irr"] is not None]
    return {
        "n": len(rows),
        "gross_yield": median(r["gross_yield"] for r in rows),
        "net_income_yield": median(r["net_income_yield"] for r in rows),
        "irr": median(irrs),
        "spread": median(r["spread"] for r in rows if r["spread"] is not None),
        "beats_btp": sum(r["beats_btp"] for r in rows),
    }


def run(csv_path):
    zones = load_zones(csv_path)
    base = Params()
    rows = [zone_result(z, base) for z in zones.values()]
    for r, z in zip(rows, zones.values()):
        r["breakeven_growth"] = breakeven_growth(z, base)
        r["required_discount_g0"] = required_discount(
            z, replace(base, price_growth=0.0))
        r["required_discount_base"] = required_discount(z, base)
    bands = {}
    for b in BANDS:
        sel = [r for r in rows if r["band"] == b]
        if sel:
            d = describe(sel)
            d["breakeven_growth"] = median(r["breakeven_growth"] for r in sel)
            d["required_discount_g0"] = median(r["required_discount_g0"]
                                               for r in sel)
            bands[b] = d
    summary = describe(rows)
    summary["breakeven_growth"] = median(r["breakeven_growth"] for r in rows)
    summary["required_discount_g0"] = median(r["required_discount_g0"]
                                             for r in rows)
    summary["required_discount_base"] = median(r["required_discount_base"]
                                               for r in rows)
    summary["net_income_above_btp"] = sum(r["net_income_yield"] >= base.btp_net
                                          for r in rows)
    grid = {
        "price_growth": (0.0, 0.01, 0.02, 0.03),
        "vacancy_months": (0.0, 1.0, 2.0, 3.0),
        "maintenance": (0.005, 0.010, 0.015),
        "rent_tax": (0.10, 0.21),
        "btp_net": (0.025, 0.0355, 0.045),
        "cadastral_ratio": (0.20, 0.35, 0.50),
        "ltv": (0.0, 0.5),
    }
    scenarios = {f: {str(v): describe([zone_result(z, replace(base, **{f: v}))
                                       for z in zones.values()])
                     for v in vals} for f, vals in grid.items()}
    concordato = replace(base, rent_tax=0.10, imu_reduction=0.25)
    scenarios["concordato_same_rent"] = describe(
        [zone_result(z, concordato) for z in zones.values()])
    waterfall = {}
    med = sorted(rows, key=lambda r: r["gross_yield"])[len(rows) // 2]
    z = zones[med["code"]]
    v0 = z["price"] * base.area_m2
    rent = 12 * z["rent"] * base.area_m2
    waterfall = {
        "zone": med["code"], "value": v0, "rent": rent,
        "vacancy": rent * base.vacancy_months / 12,
        "tax": rent * (12 - base.vacancy_months) / 12 * base.rent_tax,
        "maintenance": base.maintenance * v0,
        "imu": base.imu_rate * imu_base(v0, base),
        "purchase_costs": purchase_costs(v0, base),
    }
    waterfall["net"] = (rent - waterfall["vacancy"] - waterfall["tax"]
                        - waterfall["maintenance"] - waterfall["imu"])
    return {
        "input_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "params": asdict(base),
        "all": summary,
        "bands": bands,
        "scenarios": scenarios,
        "waterfall_median_zone": waterfall,
        "examples": {k: next(r for r in rows if r["code"] == k)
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
