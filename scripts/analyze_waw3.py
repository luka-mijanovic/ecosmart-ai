#!/usr/bin/env python3
"""Create derived comparison tables, SVG charts, and a short analysis report."""
import csv, json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "results"
COMP = OUT / "comparison"
FIG = OUT / "figures"
REPORT = OUT / "reports"
for d in (COMP, FIG, REPORT): d.mkdir(parents=True, exist_ok=True)

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def write(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(rows)
def n(v):
    try: return float(v)
    except (ValueError,TypeError): return None
def clean(v): return "" if v is None else v

countries=read(COMP/"country_indicators_long.csv")
by={}
for r in countries: by.setdefault((r['iso3c'],r['indicator']),r)
codes=["MNE","ALB","BIH","SRB","MKD","XKX","HRV","SVN"]
composition_fields={
 "food_organic":"composition_msw_food_organic_waste_percent",
 "glass":"composition_msw_glass_percent",
 "metal":"composition_msw_metal_percent",
 "paper_cardboard":"composition_msw_paper_cardboard_percent",
 "plastic":"composition_msw_plastic_percent",
 "rubber_leather":"composition_msw_rubber_leather_percent",
 "wood":"composition_msw_wood_percent",
 "yard_garden_green":"composition_msw_yard_garden_green_waste_percent",
 "textile":"composition_msw_textile_waste_percent",
 "weee":"composition_msw_weee_percent",
 "hazardous":"composition_msw_hazardous_percent",
 "diapers_hygiene":"composition_msw_diapers_and_hygiene_percent",
 "other":"composition_msw_other_percent",
}
comp_rows=[]; summaries=[]
for c in codes:
    get=lambda field: by.get((c,field),{})
    total=get('msw_total_msw_generated_tonnes_year'); pc=get('msw_total_msw_generated_kg_per_cap_per_day')
    compvals=[]; years=[]; sourceurls=[]
    for name,field in composition_fields.items():
        r=get(field); val=n(r.get('value'))
        if val is not None:
            compvals.append(val)
            if r.get('source_measurement_year'): years.append(r['source_measurement_year'])
            if r.get('source_url'): sourceurls.append(r['source_url'])
            comp_rows.append({'iso3c':c,'country_name':r.get('country_name',''),'category':name,'source_value_fraction':val,'display_percent':val*100,'source_measurement_year':r.get('source_measurement_year',''),'source':r.get('source',''),'source_url':r.get('source_url',''),'status':'reported/reference composition; source year shown'})
    cov=get('waste_collection_coverage_total_percent_of_population'); rec=get('waste_treatment_recycling_percent')
    summaries.append({'iso3c':c,'country_name':total.get('country_name',''),'generated_tonnes_per_year':total.get('value',''),'generation_reference_year':total.get('generation_reference_year',''),'generation_source_year':total.get('source_measurement_year',''),'kg_per_capita_per_day':pc.get('value',''),'per_capita_reference_year':pc.get('generation_reference_year',''),'population_people':get('population_number_of_people').get('value',''),'collection_coverage_source_fraction':cov.get('value',''),'collection_coverage_display_percent':(n(cov.get('value'))*100 if n(cov.get('value')) is not None else ''),'collection_source_year':cov.get('source_measurement_year',''),'recycling_source_fraction':rec.get('value',''),'recycling_display_percent':(n(rec.get('value'))*100 if n(rec.get('value')) is not None else ''),'recycling_source_year':rec.get('source_measurement_year',''),'composition_categories_available':len(compvals),'composition_categories_total':len(composition_fields),'composition_sum_fraction':sum(compvals) if compvals else '', 'composition_source_years':' | '.join(sorted(set(years)))})
write(COMP/'country_comparison_summary.csv',list(summaries[0]),summaries)
write(COMP/'composition_shares.csv',list(comp_rows[0]),comp_rows)

# Preserve only the Montenegro reference/projection series, with source status.
projs=[r for r in read(PROC/'country_projections.csv') if r['iso3c']=='MNE']
write(COMP/'montenegro_world_bank_projections.csv',list(projs[0]),projs)

# City records used in the MNE-focused descriptive overview.
cities=read(COMP/'city_indicators_long.csv')
city_out=[r for r in cities if r['iso3c']=='MNE']
write(COMP/'montenegro_city_records.csv',list(city_out[0]),city_out)

def svg_start(w,h,title,subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">','<rect width="100%" height="100%" fill="#fff"/>',f'<text x="35" y="38" font-family="Arial,sans-serif" font-size="23" font-weight="700" fill="#15324a">{title}</text>',f'<text x="35" y="62" font-family="Arial,sans-serif" font-size="12" fill="#52616b">{subtitle}</text>']
def esc(s): return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

# Per-capita chart: each bar carries its reported/reference year.
ordered=sorted((r for r in summaries if n(r['kg_per_capita_per_day']) is not None),key=lambda r:n(r['kg_per_capita_per_day']))
w,h=780,430; svg=svg_start(w,h,'Municipal waste generated per person','Latest country record in the World Bank dataset; reference years differ. kg/person/day')
left=200; plotw=470; top=100; rowh=35; maxv=1.7
for i,r in enumerate(ordered):
 y=top+i*rowh; v=n(r['kg_per_capita_per_day']); color='#168a79' if r['iso3c']=='MNE' else '#7da9be'
 svg += [f'<text x="{left-12}" y="{y+17}" text-anchor="end" font-family="Arial" font-size="13" fill="#263746">{esc(r["country_name"])}</text>',f'<rect x="{left}" y="{y}" width="{plotw*v/maxv:.1f}" height="22" rx="4" fill="{color}"/>',f'<text x="{left+plotw*v/maxv+8:.1f}" y="{y+16}" font-family="Arial" font-size="12" fill="#263746">{v:.2f} · {r["per_capita_reference_year"]}</text>']
svg += ['<text x="35" y="405" font-family="Arial" font-size="11" fill="#687781">Values are not same-year observations; check source years before interpreting ranks.</text>','</svg>']
(FIG/'generation_per_capita.svg').write_text('\n'.join(svg),encoding='utf8')

# Composition chart: separate horizontal mini-bars by material; blank observations remain blank.
selected=[('MNE','Montenegro'),('ALB','Albania'),('SRB','Serbia'),('MKD','North Macedonia'),('XKX','Kosovo'),('HRV','Croatia'),('SVN','Slovenia')]
materials=[('food_organic','Food/organic','#168a79'),('plastic','Plastic','#e09a36'),('paper_cardboard','Paper/cardboard','#547da8'),('glass','Glass','#8c72ad')]
w,h=920,430; svg=svg_start(w,h,'Waste composition: selected material shares','Percent of reported composition; source measurement year shown per country. Missing fields are not plotted.')
left=190; top=102; group=43; maxv=65; plotw=500
for i,(code,name) in enumerate(selected):
 y=top+i*group; years=set()
 for mat,_,_ in materials:
  rr=next((x for x in comp_rows if x['iso3c']==code and x['category']==mat),None)
  if rr and rr['source_measurement_year']: years.add(rr['source_measurement_year'])
 svg.append(f'<text x="{left-12}" y="{y+17}" text-anchor="end" font-family="Arial" font-size="12" fill="#263746">{name} ({", ".join(sorted(years)) or "year n/a"})</text>')
 for j,(mat,label,color) in enumerate(materials):
  rr=next((x for x in comp_rows if x['iso3c']==code and x['category']==mat),None)
  if rr:
   v=n(rr['display_percent']); yy=y+j*5.5
   svg.extend([f'<rect x="{left}" y="{yy}" width="{plotw*v/maxv:.1f}" height="4.5" rx="2" fill="{color}"/>',f'<text x="{left+plotw*v/maxv+6:.1f}" y="{yy+5}" font-family="Arial" font-size="9" fill="#263746">{v:.1f}%</text>'])
for j,(_,label,color) in enumerate(materials):
 x=left+j*165
 svg.extend([f'<rect x="{x}" y="408" width="10" height="10" fill="{color}"/>',f'<text x="{x+15}" y="417" font-family="Arial" font-size="11" fill="#52616b">{label}</text>'])
svg.append('</svg>'); (FIG/'composition_selected_materials.svg').write_text('\n'.join(svg),encoding='utf8')

# World Bank projected per-capita series (not a project-built forecast).
vals=[(int(r['projection_year']),float(r['msw_generated_kg_per_capita_per_day'])) for r in projs]
w,h=760,390; svg=svg_start(w,h,'Montenegro: World Bank projected waste generation','World Bank modeled series; 2022 baseline and 2030/2040/2050 projections. kg/person/day')
x0,x1,y0,y1=85,700,100,310; ymin,ymax=1.4,2.1
for tick in [1.5,1.7,1.9,2.1]:
 y=y1-(tick-ymin)/(ymax-ymin)*(y1-y0)
 svg.extend([f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#e3e9ed"/>',f'<text x="{x0-10}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="11" fill="#52616b">{tick:.1f}</text>'])
coords=[]
for year,v in vals:
 x=x0+(year-2022)/(2050-2022)*(x1-x0); y=y1-(v-ymin)/(ymax-ymin)*(y1-y0); coords.append((x,y,year,v))
svg.append('<polyline fill="none" stroke="#168a79" stroke-width="3" points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y,_,_ in coords)+'"/>')
for x,y,year,v in coords:
 svg.extend([f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#168a79"/>',f'<text x="{x:.1f}" y="{y-12:.1f}" text-anchor="middle" font-family="Arial" font-size="11" fill="#263746">{v:.2f}</text>',f'<text x="{x:.1f}" y="{y1+24}" text-anchor="middle" font-family="Arial" font-size="11" fill="#52616b">{year}</text>'])
svg += ['<text x="35" y="365" font-family="Arial" font-size="11" fill="#687781">These values come from the World Bank projection dataset, not an EcoSmart-trained model.</text>','</svg>']
(FIG/'montenegro_wb_projection.svg').write_text('\n'.join(svg),encoding='utf8')

# Report metrics
mne=next(r for r in summaries if r['iso3c']=='MNE'); mnecomp=[r for r in comp_rows if r['iso3c']=='MNE']
top_mne=sorted(mnecomp,key=lambda r:n(r['display_percent']),reverse=True)[:5]
proj_sorted=sorted(projs,key=lambda r:int(r['projection_year']))
p0,p50=proj_sorted[0],proj_sorted[-1]
pc_change=(float(p50['msw_generated_kg_per_capita_per_day'])/float(p0['msw_generated_kg_per_capita_per_day'])-1)*100
gen_change=(float(p50['msw_generated_tonnes_per_year'])/float(p0['msw_generated_tonnes_per_year'])-1)*100
comp_countries=[r for r in summaries if int(r['composition_categories_available'])>0]
report=f'''# Analiza i obrada podataka — EcoSmart AI\n\n**Datum obrade:** 9. novembar 2026.  \n**Primarni izvor:** World Bank Group, What a Waste 3.0; sirovi fajlovi, očišćene tabele i metodologija navedeni su u [data/README.md](../../data/README.md). Ova analiza čuva izvorne vrijednosti; praznine nijesu zamijenjene nulama.\n\n## Šta je pripremljeno\n\n- [Uporedni pregled zemalja](../comparison/country_comparison_summary.csv): ukupna i per capita količina, dostupnost sastava, prikupljanje i reciklaža, sa godinama izvora.\n- [Sastav otpada u dugom formatu](../comparison/composition_shares.csv): izvorni udio i procenat za prikaz, kategorija, izvorna godina i URL.\n- [Zapisi za gradove Crne Gore](../comparison/montenegro_city_records.csv): Podgorica i Kotor, uz izvorne godine i napomene.\n- [Svjetska banka — projekcije Crne Gore](../comparison/montenegro_world_bank_projections.csv): odvojena tabela sa statusom projekcije.\n- [Rječnik i profil kvaliteta](../../data/processed/data_dictionary.csv) i [izvještaj kvaliteta](../../data/processed/quality_report.json).\n\n## Poređenje država\n\nCrna Gora ima prijavljeni zapis od **{float(mne['kg_per_capita_per_day']):.2f} kg po stanovniku dnevno** (referentna 2022) i **{float(mne['generated_tonnes_per_year']):,.0f} tona godišnje**. U osmoročlanom skupu poređenja to je najveća per capita vrijednost u raspoloživim zapisima. Slijede Slovenija ({float(next(r for r in summaries if r['iso3c']=='SVN')['kg_per_capita_per_day']):.2f}; 2022), Sjeverna Makedonija ({float(next(r for r in summaries if r['iso3c']=='MKD')['kg_per_capita_per_day']):.2f}; 2023) i Hrvatska ({float(next(r for r in summaries if r['iso3c']=='HRV')['kg_per_capita_per_day']):.2f}; 2022). Ovo je poređenje najnovijih zapisa, ne strogo istovremeni rang: ostale zemlje imaju godine 2021–2023.\n\n![Per capita poređenje](../figures/generation_per_capita.svg)\n\nDostupnost pokazatelja nije jednaka. Osam zemalja ima generisanu količinu i per capita vrijednost, pokrivenost sakupljanjem dostupna je za 5/8 zemalja, a reciklaža za 7/8. Crnogorski zapis navodi **87.6% pokrivenosti sakupljanjem** (izvorna godina 2021) i **0.30% reciklaže** (2022). To su različiti pokazatelji i godine.\n\n## Sastav otpada\n\nU Crnoj Gori je najzastupljeniji bio-otpad/hrana (**{next(r for r in top_mne if r['category']=='food_organic')['display_percent']:.1f}%**), zatim plastika (**{next(r for r in top_mne if r['category']=='plastic')['display_percent']:.1f}%**), ostali otpad (**{next(r for r in top_mne if r['category']=='other')['display_percent']:.1f}%**) i papir/karton (**{next(r for r in top_mne if r['category']=='paper_cardboard')['display_percent']:.1f}%**). Crnogorski sastav je iz **2013**, pa se ne smije tumačiti kao sastav istog toka otpada koji je izmjeren po količini 2022.\n\nDostupan sastav postoji za {len(comp_countries)} od 8 zemalja; Bosna i Hercegovina nema vrijednosti ni za jednu od 13 harmonizovanih kategorija. Godine sastava se kreću od 2012 (Kosovo) do 2022 (Albanija i Slovenija). Udio hrane/organike iznosi: Albanija 58.1% (2022), Sjeverna Makedonija 45.3% (2021), Srbija 40.0% (2020), Kosovo 42.0% (2012), Hrvatska 31.35% (2015), Slovenija 14.86% (2022), Crna Gora 32.10% (2013). Razlika može odražavati stvarnu strukturu, starost i metod mjerenja; nije vremenski kontrolisano poređenje.\n\n![Izabrani materijali](../figures/composition_selected_materials.svg)\n\nGrafikon prikazuje samo prijavljene udjele za četiri izabrane kategorije. Neprikazane/prazne kategorije nijesu nule. Decimalni udjeli iz izvornog fajla pretvoreni su u procente množenjem sa 100; podaci nijesu ponovo normalizovani.\n\n## Pregled gradova\n\nSvjetska banka sadrži zapise za Podgoricu (**85,100 tona**, 2021) i Kotor (**14,216 tona**, 2021). Oba iznosa su u izvoru vezana za sakupljene/tretirane količine, ne nužno za ukupno nastali komunalni otpad. Per capita vrijednost je navedena za Podgoricu (1.217 kg/osobi/dan), a za Kotor nije dostupna. Gradovi regiona imaju različite referentne godine (u ovom skupu 2012–2023), obuhvat i definicije. Zato ih treba koristiti kao studije slučaja, ne kao rang-listu.\n\n## Buduće godine: projekcija Svjetske banke\n\nDatoteka World Bank za Crnu Goru sadrži modelirane vrijednosti za 2022, 2030, 2040. i 2050. Per capita vrijednost raste sa {float(p0['msw_generated_kg_per_capita_per_day']):.2f} u 2022. na {float(p50['msw_generated_kg_per_capita_per_day']):.2f} kg/osobi/dan u 2050. (**+{pc_change:.1f}%**); ukupna količina se mijenja za **{gen_change:+.1f}%** između tih godina. Ovo su **projekcije Svjetske banke**, ne stvarna buduća mjerenja i ne prognoza trenirana u EcoSmart-u. Metodologija koristi 2022. kao harmonizovanu osnovu, projekcije stanovništva i rast BDP-a po stanovniku/PPP; pretpostavke scenarija treba jasno označiti pri predstavljanju.\n\n![Projekcija po stanovniku](../figures/montenegro_wb_projection.svg)\n\n## Kvalitet, nedostaci i naredni korak\n\n- Country baza daje jedan referentni zapis po zemlji, a ne godišnji panel. Referentne godine država nijesu iste.\n- Kompozicija je uglavnom starija od osnovnih zapisa za količinu; izvori i godine moraju ostati uz svaku kategoriju.\n- Praznine znače „nije dostupno“, nikako nula. U analizi nijesu imputirane vrijednosti.\n- Podgorica/Kotor količine opisuju sakupljanje/tretman prema izvornim napomenama; nacionalno generisanje i gradsko sakupljanje nijesu ista veličina.\n- Projekcije Svjetske banke treba odvojiti od eventualnog EcoSmart modela. Za sopstvenu eksperimentalnu prognozu prvo preuzeti i validirati godišnju MONSTAT seriju, pa testirati jednostavan trend na ranijim godinama i mjeriti grešku na izostavljenim godinama. Trenutni What a Waste country fajl sam po sebi nije dovoljan za treniranje vremenskog ML modela.\n\n### Izvori\n\n- [World Bank What a Waste 3.0 dataset](https://datacatalog.worldbank.org/search/dataset/0039597/what-a-waste-global-database)\n- [World Bank What a Waste 3.0 report](https://documents1.worldbank.org/curated/en/099031926140025768/pdf/P501986-ef2864e0-591b-4258-9e00-75af80be0e56.pdf)\n- [World Bank projection methodology](https://documents1.worldbank.org/curated/en/099012226144066731/pdf/P501760-3b7d1207-e3ae-4d74-b42b-62a4630738ec.pdf)\n- [MONSTAT — municipal waste statistics](https://www.monstat.org/eng/page.php?id=1009&pageid=64)\n'''
(REPORT/'analiza_poredjenje_otpada.md').write_text(report,encoding='utf8')
print(f"Created {len(summaries)} country summaries, {len(comp_rows)} composition rows, {len(city_out)} Montenegro city indicator rows, {len(projs)} projection rows and 3 SVG figures.")
