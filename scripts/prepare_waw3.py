#!/usr/bin/env python3
"""Convert the official What a Waste 3.0 XLSX workbooks to documented CSVs.

Uses only Python's standard library so the conversion can be rerun offline.
Raw workbooks are read-only inputs; outputs are written under data/processed.
"""
from __future__ import annotations

import csv
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def col_number(cell_ref: str) -> int:
    letters = re.match(r"[A-Z]+", cell_ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def workbook(path: Path):
    zf = zipfile.ZipFile(path)
    strings = []
    if "xl/sharedStrings.xml" in zf.namelist():
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        strings = ["".join(t.text or "" for t in si.findall(".//m:t", NS))
                   for si in root.findall("m:si", NS)]
    wb = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    relmap = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}
    sheets = {}
    for sh in wb.find("m:sheets", NS):
        target = relmap[sh.attrib[f"{{{NS['r']}}}id"]]
        target = target.lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        root = ET.fromstring(zf.read(target))
        rows = []
        for row in root.findall(".//m:sheetData/m:row", NS):
            vals = {}
            for c in row.findall("m:c", NS):
                ref = c.attrib["r"]
                typ = c.attrib.get("t")
                v = c.find("m:v", NS)
                if typ == "s" and v is not None:
                    value = strings[int(v.text)]
                elif typ == "inlineStr":
                    value = "".join(t.text or "" for t in c.findall(".//m:t", NS))
                elif typ == "e":
                    value = ""
                else:
                    value = v.text if v is not None else ""
                vals[col_number(ref)] = value.strip() if isinstance(value, str) else value
            rows.append(vals)
        sheets[sh.attrib["name"]] = rows
    return zf, sheets


def rectangular(row):
    return [row.get(i, "") for i in range(1, max(row, default=0) + 1)]


def write_csv(path: Path, headers, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    country_path = RAW / "What_a_Waste_3.0_COUNTRY_Dataset_&_Codebook.xlsx"
    city_path = RAW / "What_a_Waste_3.0_CITY_Dataset_&_Codebook.xlsx"
    cz, cs = workbook(country_path)
    country_sheet = cs["Country dataset"]
    labels = rectangular(country_sheet[0])
    headers = rectangular(country_sheet[1])
    assert len(labels) == len(headers) == 110
    country_rows = [(rectangular(r) + [""] * len(headers))[:len(headers)] for r in country_sheet[2:]
                    if r.get(1)]
    # Normalize empty values to empty CSV fields; preserve source numerics and units.
    projected_source_cols = {f"msw_total_msw_generated_tonnes_year_projected_{y}" for y in (2022, 2030, 2040, 2050)}
    projected_source_cols |= {f"population_number_of_people_{y}" for y in (2022, 2030, 2040, 2050)}
    projected_source_cols |= {f"msw_total_msw_generated_kg_per_cap_per_day_projected_{y}" for y in (2022, 2030, 2040, 2050)}
    observed_idxs = [i for i, name in enumerate(headers) if name not in projected_source_cols]
    observed_headers = [headers[i] for i in observed_idxs]
    observed_rows = [[row[i] for i in observed_idxs] for row in country_rows]
    write_csv(OUT / "country_observed.csv", observed_headers, observed_rows)

    projection_cols = [
        "iso3c", "country_name", "income_id_2022",
        "msw_total_msw_generated_tonnes_year_projected_2022",
        "population_number_of_people_2022",
        "msw_total_msw_generated_kg_per_cap_per_day_projected_2022",
        "msw_total_msw_generated_tonnes_year_projected_2030",
        "population_number_of_people_2030",
        "msw_total_msw_generated_kg_per_cap_per_day_projected_2030",
        "msw_total_msw_generated_tonnes_year_projected_2040",
        "population_number_of_people_2040",
        "msw_total_msw_generated_kg_per_cap_per_day_projected_2040",
        "msw_total_msw_generated_tonnes_year_projected_2050",
        "population_number_of_people_2050",
        "msw_total_msw_generated_kg_per_cap_per_day_projected_2050",
    ]
    hidx = {h: i for i, h in enumerate(headers)}
    projection_rows = []
    for row in country_rows:
        base = {col: row[hidx[col]] for col in projection_cols}
        for year in (2022, 2030, 2040, 2050):
            projection_rows.append([
                base["iso3c"], base["country_name"], year, "World Bank modeled projection",
                base[f"msw_total_msw_generated_tonnes_year_projected_{year}"],
                base[f"population_number_of_people_{year}"],
                base[f"msw_total_msw_generated_kg_per_cap_per_day_projected_{year}"],
                base["income_id_2022"],
            ])
    write_csv(OUT / "country_projections.csv", [
        "iso3c", "country_name", "projection_year", "data_status",
        "msw_generated_tonnes_per_year", "population_people",
        "msw_generated_kg_per_capita_per_day", "income_group_2022",
    ], projection_rows)

    # Preserve and normalize source-level notes for country indicators.
    cb = cs.get("Codebook", [])
    cb_rows = []
    if cb:
        cb_headers = rectangular(cb[0])
        cb_rows = [(rectangular(r) + [""] * len(cb_headers))[:len(cb_headers)] for r in cb[1:] if any(r.values())]
        write_csv(OUT / "country_source_codebook.csv", cb_headers, cb_rows)
    cb_idx = {name: i for i, name in enumerate(rectangular(cb[0]))} if cb else {}
    units_by_measure = {}
    for row in cb_rows:
        measure, unit = row[cb_idx["measurement"]], row[cb_idx["units"]]
        if measure and unit and measure not in units_by_measure:
            units_by_measure[measure] = unit
    dict_rows = []
    for name, label in zip(headers, labels):
        unit = units_by_measure.get(name, "")
        if not unit:
            match = re.search(r"\(([^()]*(?:%|t/y|t/year|kg/cap[^)]*|households|population|people)[^()]*)\)\s*$", label, re.I)
            unit = match.group(1) if match else ""
        if "projected" in name or re.search(r"_(2022|2030|2040|2050)$", name):
            status = "Modeled projection; explicitly labeled in source"
        elif name in ("iso3c", "region_id", "country_name", "income_id", "income_id_2022"):
            status = "Identifier/classification"
        else:
            status = "Reported/referenced country-level value; field-specific source year is in country_source_codebook.csv"
        storage_note = "Percent fields are often stored as fractions (e.g. 0.25 means 25%); do not assume 0-100 scale." if ("%" in unit or "percent" in name) else ""
        dict_rows.append([name, label, unit, status, "Blank means not reported; preserved as blank, never treated as zero.", storage_note])
    write_csv(OUT / "data_dictionary.csv",
              ["variable", "source_label", "unit", "data_status", "missing_value_rule", "storage_note"], dict_rows)

    # City data has one row per city; export the main table and its source-level codebook.
    vz, vs = workbook(city_path)
    city_sheet = vs["City dataset"]
    city_headers = rectangular(city_sheet[0])
    city_rows = [(rectangular(r) + [""] * len(city_headers))[:len(city_headers)] for r in city_sheet[1:] if r.get(1)]
    write_csv(OUT / "city_dataset.csv", city_headers, city_rows)
    city_cb = vs.get("Codebook", [])
    if city_cb:
        cb_headers = rectangular(city_cb[0])
        cb_rows = [(rectangular(r) + [""] * len(cb_headers))[:len(cb_headers)] for r in city_cb[1:]
                   if any(r.values()) and not all(str(v).startswith("=") for v in r.values())]
        write_csv(OUT / "city_source_codebook.csv", cb_headers, cb_rows)

    # Completeness and plausibility profile. Nulls are counted per source column.
    country_missing = {headers[i]: sum(not str(r[i]).strip() for r in country_rows)
                       for i in range(len(headers))}
    city_missing = {city_headers[i]: sum(not str(r[i]).strip() for r in city_rows)
                    for i in range(len(city_headers))}
    mne = next(r for r in country_rows if r[hidx["iso3c"]] == "MNE")
    mne_record = {headers[i]: mne[i] for i in range(len(headers))}
    mne_city_rows = [r for r in city_rows if r[city_headers.index("iso3c")] == "MNE"]
    city_idx = {name: city_headers.index(name) for name in city_headers}
    city_cb_idx = {name: i for i, name in enumerate(rectangular(city_cb[0]))} if city_cb else {}
    city_units = {}
    for row in (cb_rows if city_cb else []):
        measure, unit = row[city_cb_idx["measurement"]], row[city_cb_idx["units"]]
        if measure and unit and measure not in city_units:
            city_units[measure] = unit
    city_dictionary = []
    for name in city_headers:
        nonmissing = len(city_rows) - city_missing[name]
        note = ""
        if "percent" in name.lower():
            note = "Do not assume a consistent 0–1 or 0–100 numeric scale across city records; inspect source record and units."
        city_dictionary.append([name, city_units.get(name, ""), nonmissing, len(city_rows)-nonmissing, note])
    write_csv(OUT / "city_data_dictionary.csv", ["variable", "unit_in_codebook", "non_missing_records", "missing_records", "scale_note"], city_dictionary)
    mne_cities = [{
        "city": r[city_idx["city_name"]],
        "reported_year": r[city_idx["msw_total_msw_generation_year"]],
        "reported_tonnes_per_year": r[city_idx["msw_total_msw_generated_tons_per_year"]],
        "reported_kg_per_capita_per_day": r[city_idx["msw_total_msw_generated_kg_per_cap_per_day"]],
        "population": r[city_idx["population_number_of_people"]],
    } for r in mne_city_rows]
    country_keys = [r[hidx["iso3c"]] for r in country_rows]
    city_keys = [(r[city_idx["iso3c"]], r[city_idx["city_code"]]) for r in city_rows]
    city_pct_key = "waste_collection_coverage_total_percent_of_population"
    city_pct = []
    for r in city_rows:
        try:
            city_pct.append(float(r[city_idx[city_pct_key]]))
        except (ValueError, TypeError):
            pass
    composition_cols = [name for name in headers if name.startswith("composition_msw_") and name.endswith("_percent")]
    mne_composition_values = [float(mne_record[name]) for name in composition_cols if mne_record[name] != ""]
    report = {
        "source_version": "What a Waste 3.0; workbooks last updated 2026-03-11",
        "country_rows": len(country_rows), "country_variables": len(headers),
        "city_rows": len(city_rows), "city_variables": len(city_headers),
        "city_generation_year_min_max": [min(int(r[city_idx["msw_total_msw_generation_year"]]) for r in city_rows if r[city_idx["msw_total_msw_generation_year"]].isdigit()),
                                         max(int(r[city_idx["msw_total_msw_generation_year"]]) for r in city_rows if r[city_idx["msw_total_msw_generation_year"]].isdigit())],
        "duplicate_country_iso3c_rows": len(country_keys) - len(set(country_keys)),
        "duplicate_city_iso3c_city_code_rows": len(city_keys) - len(set(city_keys)),
        "country_percentage_numeric_min_max": [0, 1],
        "city_total_collection_population_percentage_numeric_min_max": [min(city_pct), max(city_pct)],
        "city_total_collection_population_percentage_values_over_1": sum(v > 1 for v in city_pct),
        "country_years_reported_min_max": [min(int(r[hidx["msw_total_msw_generation_year"]]) for r in country_rows if r[hidx["msw_total_msw_generation_year"]].isdigit()),
                                          max(int(r[hidx["msw_total_msw_generation_year"]]) for r in country_rows if r[hidx["msw_total_msw_generation_year"]].isdigit())],
        "projection_years": [2022, 2030, 2040, 2050],
        "montenegro": {
            "iso3c": "MNE", "region": mne_record["region_id"],
            "income_group": mne_record["income_id"],
            "reported_year": mne_record["msw_total_msw_generation_year"],
            "reported_total_tonnes_per_year": mne_record["msw_total_msw_generated_tonnes_year"],
            "reported_kg_per_capita_per_day": mne_record["msw_total_msw_generated_kg_per_cap_per_day"],
            "reported_population": mne_record["population_number_of_people"],
            "food_composition_fraction": mne_record["composition_msw_food_organic_waste_percent"],
            "plastic_composition_fraction": mne_record["composition_msw_plastic_percent"],
            "total_collection_population_fraction": mne_record["waste_collection_coverage_total_percent_of_population"],
            "treatment_recycling_fraction": mne_record["waste_treatment_recycling_percent"],
            "composition_non_missing_categories": len(mne_composition_values),
            "composition_categories_total": len(composition_cols),
            "composition_sum_of_reported_fractions": sum(mne_composition_values),
            "city_rows_in_dataset": len(mne_city_rows),
            "cities": mne_cities,
            "country_fields_non_missing": sum(bool(str(v).strip()) for v in mne_record.values()),
            "country_fields_total": len(mne_record),
        },
        "country_non_missing_by_variable": {k: len(country_rows)-v for k,v in country_missing.items()},
        "country_missing_by_variable": country_missing,
        "city_non_missing_by_variable": {k: len(city_rows)-v for k,v in city_missing.items()},
        "city_missing_by_variable": city_missing,
        "quality_notes": [
            "Country dataset is a country-level repository, not a country-year panel. Each country record has its own reported waste-generation year.",
            "The separately published projection columns are modeled; they are not historical observations.",
            "Composition and treatment/collection percentages are stored as decimal fractions in this workbook in many fields (e.g. 0.25 = 25%); see source labels and codebook before display.",
            "Missing values were preserved as empty CSV fields; they were not imputed or converted to zero.",
            "The city table is a heterogeneous city repository with different measurement years and source notes; comparisons require aligning years/definitions.",
            "Montenegro has two city records (Kotor and Podgorica), both with reported waste-generation year 2021; available city fields differ and Kotor's population/per-capita field is blank.",
            "In the city table, total collection coverage as a share of population includes mixed numeric scales: the available values range from 0.25 to 94.6, with one value above 1 (Valparaíso, Chile). Do not pool or chart city percentage values before checking their source units/scale."
        ],
    }
    (OUT / "quality_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("country_rows", "country_variables", "city_rows", "city_variables", "country_years_reported_min_max", "montenegro")}, ensure_ascii=False, indent=2))
    print("Country rows/columns:", len(country_rows), len(headers))
    print("City rows/columns:", len(city_rows), len(city_headers))
    print("Country fields with <50% coverage:", [k for k,v in country_missing.items() if v > len(country_rows)/2])
    print("Montenegro city records:", len(mne_city_rows))

    # Nearby countries are suggested for exploration, not as perfectly matched peers.
    candidate_codes = ["ALB", "BIH", "SRB", "MKD", "XKX", "HRV", "SVN"]
    key = ["iso3c", "country_name", "region_id", "income_id", "msw_total_msw_generation_year",
           "msw_total_msw_generated_tonnes_year", "msw_total_msw_generated_kg_per_cap_per_day",
           "composition_msw_food_organic_waste_percent", "composition_msw_plastic_percent",
           "waste_collection_coverage_total_percent_of_population", "waste_treatment_recycling_percent"]
    comp_rows = [[r[hidx[k]] for k in key] for r in country_rows if r[hidx["iso3c"]] in candidate_codes]
    write_csv(OUT / "comparison_candidates.csv", key, comp_rows)
    cz.close(); vz.close()


if __name__ == "__main__":
    main()
