#!/usr/bin/env python3
"""Build review-ready long tables for EcoSmart's first comparison phase."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / "data" / "processed"
OUT = ROOT / "results" / "comparison"
COUNTRIES = ["MNE", "ALB", "BIH", "SRB", "MKD", "XKX", "HRV", "SVN"]
CORE = [
    "msw_total_msw_generated_tonnes_year",
    "msw_total_msw_generated_kg_per_cap_per_day",
    "population_number_of_people",
    "composition_msw_food_organic_waste_percent",
    "composition_msw_glass_percent",
    "composition_msw_metal_percent",
    "composition_msw_paper_cardboard_percent",
    "composition_msw_plastic_percent",
    "composition_msw_rubber_leather_percent",
    "composition_msw_wood_percent",
    "composition_msw_yard_garden_green_waste_percent",
    "composition_msw_textile_waste_percent",
    "composition_msw_weee_percent",
    "composition_msw_hazardous_percent",
    "composition_msw_diapers_and_hygiene_percent",
    "composition_msw_other_percent",
    "waste_collection_coverage_total_percent_of_population",
    "waste_treatment_recycling_percent",
    "waste_treatment_open_dumpsite_percent",
]
CITY_CORE = [
    "msw_total_msw_generated_tons_per_year",
    "msw_total_msw_generated_kg_per_cap_per_day",
    "population_number_of_people",
]


def read_csv(name):
    with (IN / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(name, headers, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def source_index(rows, country_field, place_field=None):
    result = {}
    for row in rows:
        key = (row.get(country_field, ""), row.get(place_field, "") if place_field else "", row.get("measurement", ""))
        result.setdefault(key, []).append(row)
    return result


def collect(rows, field, country, place, sources):
    found = sources.get((country, place or "", field), [])
    dates = sorted({r.get("date_of_measurement", "").strip() for r in found if r.get("date_of_measurement", "").strip()})
    source_names = sorted({r.get("source/reference", r.get("source", "")).strip() for r in found if r.get("source/reference", r.get("source", "")).strip()})
    urls = sorted({r.get("source/reference_url", r.get("weblink", "")).strip() for r in found if r.get("source/reference_url", r.get("weblink", "")).strip()})
    notes = sorted({r.get("notes", "").strip() for r in found if r.get("notes", "").strip()})
    units = sorted({r.get("units", "").strip() for r in found if r.get("units", "").strip()})
    join = lambda values: " | ".join(values)
    return join(dates), join(source_names), join(urls), join(notes), join(units)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    countries = read_csv("country_observed.csv")
    dictionary = {r["variable"]: r for r in read_csv("data_dictionary.csv")}
    country_sources = source_index(read_csv("country_source_codebook.csv"), "iso3c")
    country_names = {r["iso3c"]: r["country_name"] for r in countries}
    country_by_code = {r["iso3c"]: r for r in countries}
    country_rows = []
    for code in COUNTRIES:
        row = country_by_code[code]
        year = row["msw_total_msw_generation_year"]
        for field in CORE:
            date, source, url, note, source_units = collect(countries, field, code, "", country_sources)
            info = dictionary.get(field, {})
            country_rows.append({
                "iso3c": code,
                "country_name": country_names.get(code, ""),
                "income_group": row.get("income_id", ""),
                "indicator_family": "composition" if field.startswith("composition_") else ("generation" if field.startswith("msw_total_") else ("collection" if field.startswith("waste_collection_") else ("treatment" if field.startswith("waste_treatment_") else "context"))),
                "indicator": field,
                "value": row.get(field, ""),
                "unit": source_units or info.get("unit", ""),
                "generation_reference_year": year,
                "source_measurement_year": date,
                "source": source,
                "source_url": url,
                "source_notes": note,
                "data_status": "reported/reference record; source may include estimates",
                "scale_note": info.get("storage_note", ""),
            })
    write_csv("country_indicators_long.csv", [
        "iso3c", "country_name", "income_group", "indicator_family", "indicator", "value", "unit",
        "generation_reference_year", "source_measurement_year", "source", "source_url", "source_notes", "data_status", "scale_note",
    ], country_rows)

    cities = read_csv("city_dataset.csv")
    city_sources = source_index(read_csv("city_source_codebook.csv"), "iso3c", "city_name")
    city_rows = []
    for row in cities:
        code = row.get("iso3c", "")
        if code not in COUNTRIES:
            continue
        city = row.get("city_name", "")
        year = row.get("msw_total_msw_generation_year", "")
        for field in CITY_CORE:
            date, source, url, note, source_units = collect(cities, field, code, city, city_sources)
            if field == "msw_total_msw_generated_tons_per_year":
                unit = source_units or "metric tons per year"
            elif field == "msw_total_msw_generated_kg_per_cap_per_day":
                unit = source_units or "kg per capita per day"
            else:
                unit = source_units or "people"
            city_rows.append({
                "iso3c": code,
                "country_name": row.get("country_name", ""),
                "city_name": city,
                "city_code": row.get("city_code", ""),
                "indicator": field,
                "value": row.get(field, ""),
                "unit": unit,
                "generation_reference_year": year,
                "source_measurement_year": date,
                "source": source,
                "source_url": url,
                "source_notes": note,
                "data_status": "World Bank city repository value; see source/method notes",
            })
    write_csv("city_indicators_long.csv", [
        "iso3c", "country_name", "city_name", "city_code", "indicator", "value", "unit",
        "generation_reference_year", "source_measurement_year", "source", "source_url", "source_notes", "data_status",
    ], city_rows)
    print(f"Prepared {len(country_rows)} country indicator rows and {len(city_rows)} city indicator rows for {len(COUNTRIES)} comparison countries.")


if __name__ == "__main__":
    main()
