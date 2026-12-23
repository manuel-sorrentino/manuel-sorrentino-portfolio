# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Manuel Sorrentino

"""Reproduce the figures of the article "Comprare per affittare a Roma".

Python 3.10+ standard library only. Obtain the quotations file from
https://www.kaggle.com/datasets/manuelsorrentino/rome-real-estate-prices-by-omi-zone-2026-h1
and pass the directory containing it. Results are printed as JSON:

- rent-to-price elasticity (OLS of log rent on log price, zones weighted equally);
- median gross yield by price band of a 60 m2 flat;
- zones whose rent is furthest above or below the fitted curve.

Source: Agenzia Entrate - OMI. Derived calculations: Manuel Sorrentino.
Article: https://manuelsorrentino.com/comprare-per-affittare-roma.html
"""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median

CSV = "rome_omi_quotations_2026h1.csv"
COLUMNS = ("sale_eur_m2_min", "sale_eur_m2_max",
           "rent_eur_m2_month_min", "rent_eur_m2_month_max")
FLAT_M2 = 60
BUDGET_BANDS = ((0, 150_000), (150_000, 200_000), (200_000, 250_000),
                (250_000, 350_000), (350_000, math.inf))


def load_zones(path):
    """Midpoint price and rent for standard dwellings in normal condition."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    zones = {}
    for row in rows:
        if (row["semester"] != "2026H1"
                or row["property_type"] != "Abitazioni civili"
                or row["condition"] != "NORMALE"):
            continue
        values = [float(row[c]) if row[c].strip() else math.nan for c in COLUMNS]
        price_min, price_max, rent_min, rent_max = values
        if (not all(math.isfinite(v) and v > 0 for v in values)
                or price_min > price_max or rent_min > rent_max):
            continue
        if row["zone_code"] in zones:
            raise ValueError(f"Duplicate eligible zone: {row['zone_code']}")
        price = mean((price_min, price_max))
        rent = mean((rent_min, rent_max))
        zones[row["zone_code"]] = {
            "code": row["zone_code"], "band": row["fascia"],
            "name": row["zone_name"], "price": price, "rent": rent,
            "yield": 12 * rent / price,
        }
    return list(zones.values())


def ols(x, y):
    mx, my = mean(x), mean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    intercept = my - slope * mx
    residuals = [b - (intercept + slope * a) for a, b in zip(x, y)]
    r2 = 1 - sum(e * e for e in residuals) / sum((b - my) ** 2 for b in y)
    return intercept, slope, r2, residuals


def run(folder):
    zones = load_zones(folder / CSV)
    log_price = [math.log(z["price"]) for z in zones]
    log_rent = [math.log(z["rent"]) for z in zones]
    intercept, slope, r2, residuals = ols(log_price, log_rent)
    for zone, residual in zip(zones, residuals):
        zone["rent_vs_expected"] = math.exp(residual) - 1

    budget = []
    for low, high in BUDGET_BANDS:
        group = [z for z in zones if low <= z["price"] * FLAT_M2 < high]
        budget.append({
            "flat_price_from": low,
            "flat_price_to": None if math.isinf(high) else high,
            "zones": len(group),
            "median_flat_price": median(z["price"] * FLAT_M2 for z in group),
            "median_monthly_rent": median(z["rent"] * FLAT_M2 for z in group),
            "median_gross_yield": median(z["yield"] for z in group),
            "zones_by_band": {b: sum(z["band"] == b for z in group)
                              for b in "BCDER"},
        })

    ranked = sorted(zones, key=lambda z: (-z["rent_vs_expected"], z["code"]))
    keep = ("code", "name", "band", "price", "rent", "yield", "rent_vs_expected")
    return {
        "zones": len(zones),
        "median_gross_yield": median(z["yield"] for z in zones),
        "elasticity": {
            "slope": slope, "intercept": intercept, "r2": r2,
            "rent_change_for_10pct_price": 1.1 ** slope - 1,
            "rent_multiple_for_3x_price": 3 ** slope,
        },
        "budget_60m2": budget,
        "above_curve": [{k: z[k] for k in keep} for z in ranked[:10]],
        "below_curve": [{k: z[k] for k in keep} for z in ranked[-10:]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.data_dir), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
