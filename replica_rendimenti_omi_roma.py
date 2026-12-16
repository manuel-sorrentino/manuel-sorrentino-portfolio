# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Manuel Sorrentino

"""Reproduce the tables for the Rome OMI 2026 H1 working paper.

Python 3.10+ standard library only. Obtain the two input files from
https://www.kaggle.com/datasets/manuelsorrentino/rome-real-estate-prices-by-omi-zone-2026-h1
and pass the directory containing them. Results are printed as JSON.

Source: Agenzia Entrate - OMI. Derived calculations: Manuel Sorrentino.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import correlation, mean, median, quantiles


BANDS = {"B": "Centrale", "C": "Semicentrale", "D": "Periferica",
         "E": "Suburbana", "R": "Rurale"}
COLUMNS = ("sale_eur_m2_min", "sale_eur_m2_max",
           "rent_eur_m2_month_min", "rent_eur_m2_month_max")
CSV = "rome_omi_quotations_2026h1.csv"
GEOJSON = "rome_omi_zones_2026h1.geojson"


def quantile(values, percentile):
    return quantiles(values, n=100, method="inclusive")[percentile - 1]


def rank(values):
    positions = {}
    for position, value in enumerate(sorted(values), start=1):
        positions.setdefault(value, []).append(position)
    return [mean(positions[value]) for value in values]


def retained_share(months_vacant, operating_cost_share):
    return (12 - months_vacant) / 12 * (1 - operating_cost_share)


def load_sample(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        raw = list(csv.DictReader(stream))
    eligible = [
        row for row in raw
        if row["semester"] == "2026H1"
        and row["property_type"] == "Abitazioni civili"
        and row["condition"] == "NORMALE"
    ]
    zones = {}
    rejected = 0
    for row in eligible:
        endpoints = [float(row[column]) if row[column].strip() else math.nan
                     for column in COLUMNS]
        price_min, price_max, rent_min, rent_max = endpoints
        if (
            not all(math.isfinite(value) and value > 0 for value in endpoints)
            or price_min > price_max or rent_min > rent_max
        ):
            rejected += 1
            continue
        key = row["zone_code"]
        if key in zones:
            raise ValueError(f"Duplicate eligible zone: {key}")
        price = mean((price_min, price_max))
        rent = mean((rent_min, rent_max))
        zones[key] = {
            "code": key, "band": row["fascia"], "name": row["zone_name"],
            "price": price, "rent": rent,
            "price_min": price_min, "price_max": price_max,
            "rent_min": rent_min, "rent_max": rent_max,
            "reported": float(row["gross_yield_mid"]),
            "mid": 12 * rent / price,
            "low": 12 * rent_min / price_max,
            "high": 12 * rent_max / price_min,
            "low_same": 12 * rent_min / price_min,
            "high_same": 12 * rent_max / price_max,
        }
    return raw, zones, rejected


def summarize(rows):
    central = [row["mid"] for row in rows]
    return {
        "n": len(rows),
        "price": median(row["price"] for row in rows),
        "rent": median(row["rent"] for row in rows),
        "mean": mean(central),
        "median": median(central),
        "min": min(central), "max": max(central),
        "p10": quantile(central, 10), "p25": quantile(central, 25),
        "p75": quantile(central, 75), "p90": quantile(central, 90),
        "lower": median(row["low"] for row in rows),
        "upper": median(row["high"] for row in rows),
        "width": median(row["high"] - row["low"] for row in rows),
        "mean_log_rent": mean(math.log(row["rent"]) for row in rows),
        "mean_log_price": mean(math.log(row["price"]) for row in rows),
        "mean_log_yield": mean(math.log(row["mid"]) for row in rows),
    }


def compare_rank(rows, alternative):
    fields = ("mid", alternative)
    ranks = [rank([row[field] for row in rows]) for field in fields]
    ordered = [sorted(rows, key=lambda row: (-row[field], row["code"]))
               for field in fields]
    count = math.ceil(len(rows) / 4)
    members = [{row["code"] for row in group[:count]} for group in ordered]
    return {
        "spearman": correlation(*ranks), "top_n": count,
        "top_overlap": len(members[0] & members[1]),
        "median": median(row[alternative] for row in rows),
    }


def run(folder):
    quotation_file = folder / CSV
    geometry_file = folder / GEOJSON
    raw, zones, rejected = load_sample(quotation_file)
    with geometry_file.open(encoding="utf-8-sig") as stream:
        features = json.load(stream)["features"]
    geometry_codes = {feature["properties"]["zone_code"] for feature in features}
    quotation_codes = {row["zone_code"] for row in raw}
    if len(geometry_codes) != len(features) or not set(zones) <= geometry_codes:
        raise ValueError("Geometry codes are not a unique superset of the sample")
    rows = list(zones.values())
    bands = {band: summarize([row for row in rows if row["band"] == band])
             for band in BANDS}
    scenarios = [
        {"id": key, "vacancy": months, "cost_share": costs,
         "factor": retained_share(months, costs),
         "median": median(row["mid"] for row in rows)
         * retained_share(months, costs)}
        for key, months, costs in (("G", 0, 0), ("S1", 1, .10), ("S2", 2, .20))
    ]
    return {
        "input_sha256": {file.name: hashlib.sha256(file.read_bytes()).hexdigest()
                         for file in (quotation_file, geometry_file)},
        "coverage": {
            "geometry_count": len(features),
            "quotation_rows": len(raw), "quotation_zones": len(quotation_codes),
            "used_zones": len(zones), "excluded_zones": len(geometry_codes - zones.keys()),
            "no_quotation_rows": sorted(geometry_codes - quotation_codes),
            "other_only": sorted((geometry_codes & quotation_codes) - zones.keys()),
            "invalid_eligible_rows": rejected,
        },
        "all": summarize(rows),
        "bands": bands,
        "rounded_csv_median": median(row["reported"] for row in rows),
        "rank_checks": {alt: compare_rank(rows, alt)
                        for alt in ("low_same", "high_same", "low", "high")},
        "scenarios": scenarios,
        "examples": {key: zones[key] for key in ("B31", "C11", "C32", "E79", "E170")},
        "zones": zones,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.data_dir), indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
