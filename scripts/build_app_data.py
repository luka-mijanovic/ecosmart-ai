#!/usr/bin/env python3
"""
EcoSmart AI demo — priprema podataka za aplikaciju.

Čita VEĆ OBRAĐENE What a Waste 3.0 tabele iz results/global/ (i meta-podatke iz
data/processed/) i pravi:
  - app/data/ecosmart_data.json   (kompaktni podaci za interfejs)
  - app/index.html                (template.html sa ugrađenim podacima, radi i bez servera)

Pravila (namjerno stroga):
  - ništa se ne izmišlja i ne popunjava; prazno polje ostaje prazno (null -> "Nije dostupno")
  - procenti iz radnih svezaka čuvani kao udio 0–1 prikazuju se kao 0–100 %;
    vrijednost procenta > 1 ima nejasnu skalu, prikazuje se izvorno i ne ulazi u grafikone
  - per capita 0 bez referentne godine i bez izvora (Benin, Burundi, Čad, Džibuti)
    tretira se kao nedostupno, ne kao nula
  - projekcije Svjetske banke čuvaju se odvojeno od prijavljenih vrijednosti

Pokretanje (iz korijena projekta):  python3 scripts/build_app_data.py
Potrebna je samo standardna Python 3 biblioteka.
"""
import csv, json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOBAL = os.path.join(ROOT, "results", "global")
PROCESSED = os.path.join(ROOT, "data", "processed")
APP = os.path.join(ROOT, "app")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def num(x):
    if x is None:
        return None
    x = str(x).strip()
    if x == "" or x.lower() == "nan":
        return None
    try:
        v = float(x)
    except ValueError:
        return None
    return None if math.isnan(v) else v


def year_str(x):
    v = (x or "").strip()
    if not v or v.lower() == "nan":
        return None
    try:
        f = float(v)
        return str(int(f))
    except ValueError:
        return v  # npr. "2008-2013"


def clean(x):
    x = (x or "").strip()
    return x if x and x.lower() != "nan" else None


def rnd(v, d=6):
    if v is None:
        return None
    return float(f"{v:.{d}g}")


# --- Indikatori koje aplikacija prikazuje (ključ -> kratka oznaka) ------------------
IND = {
    "gen_t": ["msw_total_msw_generated_tonnes_year", "msw_total_msw_generated_tons_per_year"],
    "gen_pc": ["msw_total_msw_generated_kg_per_cap_per_day"],
    "pop": ["population_number_of_people"],
}
COMP = ["food_organic_waste", "glass", "metal", "paper_cardboard", "plastic", "rubber_leather", "wood",
        "yard_garden_green_waste", "textile_waste", "weee", "hazardous", "diapers_and_hygiene", "other"]
for c in COMP:
    IND["comp_" + c] = [f"composition_msw_{c}_percent"]
COLL = ["total_percent_of_population", "total_percent_of_households", "total_percent_of_waste",
        "total_percent_of_geographical_area", "urban_percent_of_population", "urban_percent_of_households",
        "urban_percent_of_waste", "rural_percent_of_population", "rural_percent_of_households", "rural_percent_of_waste"]
for c in COLL:
    IND["coll_" + c] = [f"waste_collection_coverage_{c}"]
TREAT = ["open_dumpsite", "controlled_landfill", "sanitary_landfill_landfill_gas_system", "landfill_unspecified",
         "anaerobic_digestion", "compost", "recycling", "incineration", "mbt", "rdf", "other"]
for t in TREAT:
    IND["tr_" + t] = [f"waste_treatment_{t}_percent"]
IND["tr_uncollected"] = ["waste_uncollected_percent"]
IND["tr_unaccounted"] = ["waste_treatment_unaccounted_for_percent"]
NONMSW = ["agricultural_waste_generated_tonnes_year", "construction_and_demolition_waste_generated_tonnes_year",
          "e_waste_generated_tonnes_year", "hazardous_waste_generated_tonnes_year",
          "industrial_waste_generated_excluding_mining_tonnes_year", "mining_waste_generated_tonnes_year",
          "medical_waste_generated_tonnes_year"]
for n in NONMSW:
    IND["nm_" + n.split("_waste")[0].split("_generated")[0]] = [f"non_msw_waste_{n}"]
REV = {src: key for key, srcs in IND.items() for src in srcs}

sources, src_idx = [], {}
notes, note_idx = [], {}


def src_id(text, url):
    text, url = clean(text), clean(url)
    if not text and not url:
        return -1
    k = (text or "", url or "")
    if k not in src_idx:
        src_idx[k] = len(sources)
        sources.append([text or "", url or ""])
    return src_idx[k]


def note_id(text):
    text = clean(text)
    if not text:
        return -1
    if text not in note_idx:
        note_idx[text] = len(notes)
        notes.append(text)
    return note_idx[text]


ZERO_NOTE = ("Izvorni zapis sadrži 0 bez referentne godine i bez izvora; aplikacija ga prikazuje kao "
             "„Nije dostupno“ i isključuje iz rangiranja.")
SCALE_NOTE = ("Vrijednost je veća od 1, a ostali zapisi ovog polja su udjeli 0–1; skala nije jasna. "
              "Prikazana je izvorna vrijednost i ne ulazi u grafikone.")


def build_indicators(long_rows, key_fn):
    """Vraća {lokacija: {ind: [vrijednost, godina_mjerenja, ref_godina, izvor, napomena, flag]}}"""
    out = {}
    for r in long_rows:
        k = REV.get(r["indicator"])
        if not k:
            continue
        loc = key_fn(r)
        unit = clean(r.get("unit")) or ""
        v = num(r["numeric_value"])
        flag = ""
        note = clean(r.get("source_notes"))
        if v is not None:
            if k.startswith("comp_"):
                v = num(r["display_composition_percent"])
            elif unit.startswith("%"):
                if v <= 1:
                    v = v * 100
                else:
                    flag = "scale"
                    note = SCALE_NOTE + (" " + note if note else "")
        ry = year_str(r.get("reference_year"))
        if k == "gen_pc" and v == 0 and not ry and not clean(r.get("source")):
            v, flag, note = None, "zero", ZERO_NOTE
        raw = clean(r.get("raw_source_value"))
        if v is None and flag != "zero":
            # nema vrijednosti: ne čuvamo izvor da se ne bi prikazao kao da postoji podatak
            if raw and raw not in ("—", "-"):
                out.setdefault(loc, {})[k] = [None, None, ry, -1, note_id(f"Izvorni nebrojčani unos: {raw}"), "text"]
            continue
        out.setdefault(loc, {})[k] = [
            rnd(v, 12) if v is not None else None,
            year_str(r.get("source_measurement_year")),
            ry,
            src_id(r.get("source"), r.get("source_url")),
            note_id(note),
            flag,
        ]
    return out



# --- EcoSmart model: otpad po stanovniku ~ BDP po stanovniku (log-log regresija) ----------------
def fit_model(locs):
    """Prosta linearna regresija ln(kg/os/dan) = a + b*ln(BDP po stanovniku, USD) na državama koje imaju
    prijavljenu količinu po stanovniku (> 0), BDP i stanovništvo. BDP je iz radne sveske (WB WDI, current US$,
    usklađen sa godinom zapisa). Vraća parametre, unakrsnu provjeru (leave-one-out) i podatke za grafikon.
    Samo standardna biblioteka."""
    obs = {r["iso3c"]: r for r in read_csv(os.path.join(PROCESSED, "country_observed.csv"))}
    gpc, pts = {}, []
    for l in locs:
        if l["type"] != "country":
            continue
        r = obs.get(l["iso"]) or {}
        g, p = num(r.get("gdp")), num(r.get("population_number_of_people"))
        if g and p and g > 0 and p > 0:
            gpc[l["iso"]] = g / p
        e = l["ind"].get("gen_pc")
        if l["iso"] in gpc and e and e[0] and e[0] > 0 and e[5] != "zero":
            pts.append([l["iso"], gpc[l["iso"]], e[0]])
    n = len(pts)
    if n < 10:
        return None
    xs = [math.log(p[1]) for p in pts]
    ys = [math.log(p[2]) for p in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = my - b * mx
    res = [y - (a + b * x) for x, y in zip(xs, ys)]
    sse = sum(r * r for r in res)
    sst = sum((y - my) ** 2 for y in ys)
    se_b = math.sqrt(sse / (n - 2) / sxx)
    smear = sum(math.exp(r) for r in res) / n          # Duan smearing za povratak iz logaritma
    # leave-one-out: ostatak / (1 - h_ii)
    loo = [y - r / (1 - (1 / n + (x - mx) ** 2 / sxx)) for x, y, r in zip(xs, ys, res)]
    cv_sse = sum((y - l_) ** 2 for y, l_ in zip(ys, loo))
    cv_pred = [math.exp(l_) * smear for l_ in loo]
    abs_err = [abs(cp - p[2]) for cp, p in zip(cv_pred, pts)]
    ape = sorted(abs(cp / p[2] - 1) for cp, p in zip(cv_pred, pts))
    mdape = (ape[n // 2] if n % 2 else (ape[n // 2 - 1] + ape[n // 2]) / 2) * 100
    return {
        "a": a, "b": b, "se_b": se_b, "smear": smear, "n": n,
        "r2": 1 - sse / sst, "cv_r2": 1 - cv_sse / sst,
        "cv_mae": sum(abs_err) / n, "cv_mdape": mdape,
        "gpc": {k: rnd(v, 7) for k, v in gpc.items()},
        "pts": [[p[0], rnd(p[1], 6), rnd(p[2], 5), rnd(cp, 5)] for p, cp in zip(pts, cv_pred)],
    }


def main():
    c_long = read_csv(os.path.join(GLOBAL, "country_indicators_global_long.csv"))
    t_long = read_csv(os.path.join(GLOBAL, "city_indicators_global_long.csv"))
    c_cmp = read_csv(os.path.join(GLOBAL, "country_comparison_all.csv"))
    t_cmp = read_csv(os.path.join(GLOBAL, "city_comparison_all.csv"))

    c_ind = build_indicators(c_long, lambda r: "c:" + r["iso3c"])
    t_ind = build_indicators(t_long, lambda r: f"t:{r['iso3c']}:{r['city_code']}")

    locs = []
    for r in c_cmp:
        lid = "c:" + r["iso3c"]
        locs.append({
            "id": lid, "type": "country", "name": r["country_name"], "iso": r["iso3c"],
            "region": clean(r["region"]), "income": clean(r["income_group"]),
            "ry": year_str(r["reference_year"]), "pom": clean(r["source_point_of_measurement"]),
            "csum": rnd(num(r["composition_sum_fraction"]), 5),
            "ncomp": int(num(r["composition_categories_reported"]) or 0),
            "ind": c_ind.get(lid, {}),
        })
    for r in t_cmp:
        lid = f"t:{r['iso3c']}:{r['city_code']}"
        locs.append({
            "id": lid, "type": "city", "name": r["city_name"], "country": r["country_name"], "iso": r["iso3c"],
            "region": clean(r["region"]), "ry": year_str(r["reference_year"]),
            "pom": clean(r["point_of_measurement"]), "expl": clean(r["additional_explanation"]),
            "csum": rnd(num(r["composition_sum_fraction"]), 5),
            "ncomp": int(num(r["composition_categories_reported"]) or 0),
            "ind": t_ind.get(lid, {}),
        })

    # Projekcije Svjetske banke (modelirane) — odvojeno
    proj = {}
    for r in read_csv(os.path.join(GLOBAL, "country_projections_all.csv")):
        proj.setdefault(r["iso3c"], []).append([
            int(r["projection_year"]), rnd(num(r["msw_generated_tonnes_per_year"]), 12),
            rnd(num(r["population_people"]), 12), rnd(num(r["msw_generated_kg_per_capita_per_day"]), 6)])
    for v in proj.values():
        v.sort()
    world = [{
        "year": int(r["projection_year"]), "t": num(r["sum_country_projected_tonnes_per_year"]),
        "pop": num(r["sum_country_projected_population"]),
        "kg_pw": num(r["population_weighted_kg_per_capita_per_day_from_total"]),
        "kg_med": num(r["median_country_per_capita_kg_day"]), "n": int(num(r["countries_with_numeric_tonnage"]))}
        for r in read_csv(os.path.join(GLOBAL, "world_projection_summary.csv"))]

    regional = [{
        "region": r["region"], "ind": r["indicator"], "n": int(num(r["records_with_numeric_value"])),
        "total": int(num(r["country_economy_records"])), "med": num(r["median"]), "p25": num(r["p25"]),
        "p75": num(r["p75"])} for r in read_csv(os.path.join(GLOBAL, "regional_country_comparison.csv"))]

    comp_dist = [{
        "level": r["geography_level"], "key": "comp_" + r["category_variable"][len("composition_msw_"):-len("_percent")],
        "n": int(num(r["records_with_value"])), "total": int(num(r["records_total"])),
        "med": num(r["median_reported_percent"]), "p25": num(r["p25_reported_percent"]),
        "p75": num(r["p75_reported_percent"])} for r in read_csv(os.path.join(GLOBAL, "composition_distribution_global.csv"))]

    with open(os.path.join(GLOBAL, "global_quality_profile.json"), encoding="utf-8") as f:
        prof = json.load(f)
    qr_path = os.path.join(PROCESSED, "quality_report.json")
    qnotes = []
    if os.path.exists(qr_path):
        with open(qr_path, encoding="utf-8") as f:
            qnotes = json.load(f).get("quality_notes", [])

    data = {
        "meta": {
            "source": "World Bank — What a Waste 3.0 Global Database",
            "source_url": "https://datacatalog.worldbank.org/search/dataset/0039597/what-a-waste-global-database",
            "workbooks_updated": prof.get("source_update_as_captured"),
            "country_records": prof.get("country_economy_records"), "city_records": prof.get("city_records"),
            "country_years": [prof.get("country_reference_year_min"), prof.get("country_reference_year_max")],
            "city_years": [prof.get("city_reference_year_min"), prof.get("city_reference_year_max")],
            "country_numeric_tonnage": prof.get("country_numeric_annual_tonnage"),
            "country_numeric_per_capita": prof.get("country_numeric_per_capita"),
            "city_numeric_tonnage": prof.get("city_numeric_annual_tonnage"),
            "city_numeric_per_capita": prof.get("city_numeric_per_capita"),
            "quality_notes": qnotes,
        },
        "sources": sources, "notes": notes, "locs": locs, "proj": proj, "world": world,
        "regional": regional, "compDist": comp_dist,
        "model": fit_model(locs),
    }

    os.makedirs(os.path.join(APP, "data"), exist_ok=True)
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # jedan izvorni naziv iz radne sveske ima oštećen znak (U+FFFD); čuva se kao JSON escape
    js = js.replace("\ufffd", "\\ufffd")
    with open(os.path.join(APP, "data", "ecosmart_data.json"), "w", encoding="utf-8") as f:
        f.write(js)
    tpl_path = os.path.join(APP, "template.html")
    if os.path.exists(tpl_path):
        with open(tpl_path, encoding="utf-8") as f:
            tpl = f.read()
        safe = js.replace("</", "<\\/")
        body = tpl.replace("/*__ECOSMART_DATA__*/null", safe)
        head = ('<!doctype html>\n<html lang="sr-Latn-ME">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
        with open(os.path.join(APP, "index.html"), "w", encoding="utf-8") as f:
            f.write(head + body + "\n</html>\n")
    print(f"OK: {len(locs)} lokacija, {len(sources)} izvora, {len(notes)} napomena, "
          f"{len(proj)} država s projekcijama; JSON {len(js)/1024:.0f} KB")


if __name__ == "__main__":
    sys.exit(main())
