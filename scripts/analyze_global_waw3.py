#!/usr/bin/env python3
"""Global country/city comparison for all What a Waste 3.0 records."""
import csv, json, math, statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROC=ROOT/'data'/'processed'; OUT=ROOT/'results'/'global'; FIG=OUT/'figures'
OUT.mkdir(parents=True,exist_ok=True); FIG.mkdir(parents=True,exist_ok=True)

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(rows)
def num(x):
    try:
        s=str(x).strip().replace(',','')
        if not s or s in {'—','-','–','N/A','n/a','NA'}: return None
        v=float(s); return v if math.isfinite(v) else None
    except (ValueError,TypeError): return None
def quantile(vals,p):
    a=sorted(vals)
    if not a:return ''
    k=(len(a)-1)*p; lo=int(k); hi=min(lo+1,len(a)-1)
    return a[lo]+(a[hi]-a[lo])*(k-lo)
def esc(x): return str(x).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
def title_svg(w,h,title,subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">','<rect width="100%" height="100%" fill="white"/>',f'<text x="28" y="34" font-family="Arial" font-size="21" font-weight="bold" fill="#15324a">{esc(title)}</text>',f'<text x="28" y="56" font-family="Arial" font-size="11" fill="#52616b">{esc(subtitle)}</text>']

country=read(PROC/'country_observed.csv'); city=read(PROC/'city_dataset.csv'); projections=read(PROC/'country_projections.csv')
country_cb=read(PROC/'country_source_codebook.csv'); city_cb=read(PROC/'city_source_codebook.csv'); dictionary=read(PROC/'data_dictionary.csv')
dict_by={r['variable']:r for r in dictionary}
csrc={(r.get('iso3c',''),r.get('measurement','')):r for r in country_cb}
vsrc={(r.get('iso3c',''),r.get('city_name',''),r.get('measurement','')):r for r in city_cb}
comp_fields=[x for x in country[0] if x.startswith('composition_msw_') and x.endswith('_percent')]
country_fields=['msw_total_msw_generated_tonnes_year','msw_total_msw_generated_kg_per_cap_per_day','population_number_of_people']+comp_fields+[x for x in country[0] if x.startswith(('waste_collection_coverage_','waste_treatment_','waste_uncollected_percent','non_msw_waste_'))]
city_fields=['msw_total_msw_generated_tons_per_year','msw_total_msw_generated_kg_per_cap_per_day','population_number_of_people']+[x for x in city[0] if x.startswith('composition_msw_') or x.startswith(('waste_collection_coverage_','waste_treatment_','waste_uncollected_percent'))]

def long_data(records,fields,level):
    out=[]
    for r in records:
        for f in fields:
            raw=r.get(f,''); value=num(raw)
            if level=='country':
                src=csrc.get((r.get('iso3c',''),f),{})
                ids={'iso3c':r.get('iso3c',''),'country_name':r.get('country_name',''),'city_name':'','region':r.get('region_id',''),'city_code':''}
            else:
                src=vsrc.get((r.get('iso3c',''),r.get('city_name',''),f),{})
                ids={'iso3c':r.get('iso3c',''),'country_name':r.get('country_name',''),'city_name':r.get('city_name',''),'region':r.get('region_id',''),'city_code':r.get('city_code','')}
            display=(value*100 if value<=1 else value) if value is not None and f.startswith('composition_msw_') else ''
            out.append({**ids,'indicator':f,'raw_source_value':raw,'numeric_value':value if value is not None else '', 'display_composition_percent':display,'unit':src.get('units',dict_by.get(f,{}).get('unit','')),'reference_year':r.get('msw_total_msw_generation_year',''),'source_measurement_year':src.get('date_of_measurement',''),'source':src.get('source/reference',src.get('source','')),'source_url':src.get('source/reference_url',src.get('weblink','')),'source_notes':src.get('notes',''),'data_status':'reported/reference observation; field-specific source year shown'})
    return out

clong=long_data(country,country_fields,'country'); vlong=long_data(city,city_fields,'city')
write(OUT/'country_indicators_global_long.csv',clong); write(OUT/'city_indicators_global_long.csv',vlong)

country_summary=[]
for r in country:
    pc=num(r.get('msw_total_msw_generated_kg_per_cap_per_day')); tonnes=num(r.get('msw_total_msw_generated_tonnes_year'))
    vals=[num(r.get(f)) for f in comp_fields]; vals=[x for x in vals if x is not None]
    country_summary.append({'iso3c':r.get('iso3c',''),'country_name':r.get('country_name',''),'region':r.get('region_id',''),'income_group':r.get('income_id',''),'reference_year':r.get('msw_total_msw_generation_year',''),'generated_tonnes_per_year':tonnes if tonnes is not None else '', 'kg_per_capita_per_day':pc if pc is not None else '', 'population_people':num(r.get('population_number_of_people')) or '', 'composition_categories_reported':len(vals),'composition_categories_total':len(comp_fields),'composition_sum_fraction':sum(vals) if vals else '', 'per_capita_comparison_eligible':bool(pc is not None and pc>0 and str(r.get('msw_total_msw_generation_year','')).isdigit()),'source_point_of_measurement':r.get('msw_total_msw_generated_point_of_measurement','')})
eligible=sorted([r for r in country_summary if r['per_capita_comparison_eligible']],key=lambda r:r['kg_per_capita_per_day'],reverse=True)
for i,r in enumerate(eligible,1): r['per_capita_rank_among_records']=i
for r in country_summary:r.setdefault('per_capita_rank_among_records','')
write(OUT/'country_comparison_all.csv',country_summary)

city_summary=[]
for r in city:
    pc=num(r.get('msw_total_msw_generated_kg_per_cap_per_day')); tonnes=num(r.get('msw_total_msw_generated_tons_per_year'))
    vals=[num(r.get(f)) for f in comp_fields]; vals=[x for x in vals if x is not None]
    city_summary.append({'iso3c':r.get('iso3c',''),'country_name':r.get('country_name',''),'city_name':r.get('city_name',''),'city_code':r.get('city_code',''),'region':r.get('region_id',''),'reference_year':r.get('msw_total_msw_generation_year',''),'generated_tonnes_per_year':tonnes if tonnes is not None else '', 'kg_per_capita_per_day':pc if pc is not None else '', 'population_people':num(r.get('population_number_of_people')) or '', 'population_UN':num(r.get('population_number_of_people_UN')) or '', 'composition_categories_reported':len(vals),'composition_categories_total':len(comp_fields),'composition_sum_fraction':sum(vals) if vals else '', 'point_of_measurement':r.get('msw_total_msw_generated_point_of_measurement',''),'additional_explanation':r.get('msw_total_msw_generated_additional_explanation','')})
city_eligible=sorted([r for r in city_summary if num(r['kg_per_capita_per_day']) is not None and num(r['kg_per_capita_per_day'])>0 and str(r['reference_year']).isdigit()],key=lambda r:num(r['kg_per_capita_per_day']),reverse=True)
country_tonnage=sorted([r for r in country_summary if num(r['generated_tonnes_per_year']) is not None and str(r['reference_year']).isdigit()],key=lambda r:num(r['generated_tonnes_per_year']),reverse=True)
city_tonnage=sorted([r for r in city_summary if num(r['generated_tonnes_per_year']) is not None and str(r['reference_year']).isdigit()],key=lambda r:num(r['generated_tonnes_per_year']),reverse=True)
for i,r in enumerate(city_eligible,1):r['per_capita_rank_among_city_records']=i
for r in city_summary:r.setdefault('per_capita_rank_among_city_records','')
write(OUT/'city_comparison_all.csv',city_summary)

def composition_summary(records,level):
    out=[]
    for f in comp_fields:
        vals=[]
        for r in records:
            v=num(r.get(f))
            if v is not None: vals.append(v*100 if v<=1 else v)
        out.append({'geography_level':level,'category_variable':f,'category_label':dict_by.get(f,{}).get('source_label',f),'records_with_value':len(vals),'records_total':len(records),'median_reported_percent':statistics.median(vals) if vals else '', 'mean_reported_percent':statistics.mean(vals) if vals else '', 'p25_reported_percent':quantile(vals,.25),'p75_reported_percent':quantile(vals,.75),'minimum_reported_percent':min(vals) if vals else '', 'maximum_reported_percent':max(vals) if vals else '', 'aggregation_note':'Unweighted distribution of reported shares; not a mass-weighted global composition'})
    return out
comps=composition_summary(country,'country/economy')+composition_summary(city,'city'); write(OUT/'composition_distribution_global.csv',comps)

regions=sorted(set(r.get('region_id','') for r in country)-{''}); regional=[]
for reg in regions:
    rr=[r for r in country if r.get('region_id')==reg]
    for f,key in [('msw_total_msw_generated_kg_per_cap_per_day','kg_per_capita_per_day'),('msw_total_msw_generated_tonnes_year','generated_tonnes_per_year')]:
        vals=[num(r.get(f)) for r in rr]; vals=[v for v in vals if v is not None and (key!='kg_per_capita_per_day' or v>0)]
        regional.append({'region':reg,'indicator':key,'records_with_numeric_value':len(vals),'country_economy_records':len(rr),'median':statistics.median(vals) if vals else '', 'p25':quantile(vals,.25),'p75':quantile(vals,.75),'unit':'kg/person/day' if 'capita' in f else 'tonnes/year'})
write(OUT/'regional_country_comparison.csv',regional)

proj_rows=[{**r,'data_status':'World Bank modeled projection; not observed future data'} for r in projections]
write(OUT/'country_projections_all.csv',proj_rows)
projection_summary=[]
for y in sorted(set(r['projection_year'] for r in projections),key=int):
    rr=[r for r in projections if r['projection_year']==y]
    ts=[num(r.get('msw_generated_tonnes_per_year')) for r in rr]; ts=[v for v in ts if v is not None]
    ps=[num(r.get('population_people')) for r in rr]; ps=[v for v in ps if v is not None]
    pcs=[num(r.get('msw_generated_kg_per_capita_per_day')) for r in rr]; pcs=[v for v in pcs if v is not None]
    total_t=sum(ts) if len(ts)==len(rr) else ''; total_p=sum(ps) if len(ps)==len(rr) else ''
    weighted=total_t*1000/(total_p*365) if total_t!='' and total_p else ''
    projection_summary.append({'projection_year':y,'countries_in_source':len(rr),'countries_with_numeric_tonnage':len(ts),'countries_with_numeric_population':len(ps),'sum_country_projected_tonnes_per_year':total_t,'sum_country_projected_population':total_p,'population_weighted_kg_per_capita_per_day_from_total':weighted,'median_country_per_capita_kg_day':statistics.median(pcs) if pcs else '', 'data_status':'World Bank modeled projection; aggregated from country projection records'})
write(OUT/'world_projection_summary.csv',projection_summary)

def count_num(rs,f):return sum(num(r.get(f)) is not None for r in rs)
quality={'source':'World Bank What a Waste 3.0 country and city workbooks','source_update_as_captured':'2026-03-11','country_economy_records':len(country),'city_records':len(city),'country_reference_year_min':min(int(r['msw_total_msw_generation_year']) for r in country if str(r.get('msw_total_msw_generation_year','')).isdigit()),'country_reference_year_max':max(int(r['msw_total_msw_generation_year']) for r in country if str(r.get('msw_total_msw_generation_year','')).isdigit()),'city_reference_year_min':min(int(r['msw_total_msw_generation_year']) for r in city if str(r.get('msw_total_msw_generation_year','')).isdigit()),'city_reference_year_max':max(int(r['msw_total_msw_generation_year']) for r in city if str(r.get('msw_total_msw_generation_year','')).isdigit()),'country_numeric_annual_tonnage':count_num(country,'msw_total_msw_generated_tonnes_year'),'country_numeric_per_capita':count_num(country,'msw_total_msw_generated_kg_per_cap_per_day'),'city_numeric_annual_tonnage':count_num(city,'msw_total_msw_generated_tons_per_year'),'city_numeric_per_capita':count_num(city,'msw_total_msw_generated_kg_per_cap_per_day'),'country_per_capita_zero_records':[{'iso3c':r['iso3c'],'country_name':r['country_name'],'year':r.get('msw_total_msw_generation_year','')} for r in country if num(r.get('msw_total_msw_generated_kg_per_cap_per_day'))==0],'country_composition_numeric_coverage':{f:count_num(country,f) for f in comp_fields},'city_composition_numeric_coverage':{f:count_num(city,f) for f in comp_fields}}
(OUT/'global_quality_profile.json').write_text(json.dumps(quality,indent=2,ensure_ascii=False),encoding='utf8')

def bar_chart(path,title,subtitle,rs,label,value,year,formatter,limit=15):
    data=rs[:limit]; w=900; h=max(240,88+25*len(data)); left=270; plot=465
    mx=max([num(r.get(value)) for r in data if num(r.get(value)) is not None] or [1]); s=title_svg(w,h,title,subtitle)
    for i,r in enumerate(data):
        v=num(r.get(value)); y=78+i*25; lab=f"{r.get(label,'')} · {r.get(year) or 'year n/a'}"
        s.extend([f'<text x="{left-10}" y="{y+14}" text-anchor="end" font-family="Arial" font-size="11" fill="#263746">{esc(lab)}</text>',f'<rect x="{left}" y="{y}" width="{plot*v/mx:.1f}" height="17" rx="3" fill="#248b78"/>',f'<text x="{left+plot*v/mx+7:.1f}" y="{y+13}" font-family="Arial" font-size="10" fill="#263746">{formatter(v)}</text>'])
    s.append(f'<text x="28" y="{h-12}" font-family="Arial" font-size="10" fill="#64737e">Ranked records; years, sources, and definitions vary.</text></svg>')
    (FIG/path).write_text('\n'.join(s),encoding='utf8')
bar_chart('countries_per_capita_top15.svg','Highest reported country/economy waste generation per person','Positive records with reference year; kg/person/day',eligible,'country_name','kg_per_capita_per_day','reference_year',lambda v:f'{v:.2f}')
bar_chart('cities_per_capita_top15.svg','Highest reported city waste generation per person','Positive records with reference year; kg/person/day',city_eligible,'city_name','kg_per_capita_per_day','reference_year',lambda v:f'{v:.2f}')
bar_chart('countries_total_tonnage_top15.svg','Highest reported annual waste quantities by country/economy','Tonnes/year; reference year shown; heterogeneous records',country_tonnage,'country_name','generated_tonnes_per_year','reference_year',lambda v:f'{v/1e6:.1f}M')
bar_chart('cities_total_tonnage_top15.svg','Highest reported annual waste quantities by city','Tonnes/year; reference year shown; heterogeneous records',city_tonnage,'city_name','generated_tonnes_per_year','reference_year',lambda v:f'{v/1e6:.2f}M')
for lev,name in [('country/economy','composition_country_medians.svg'),('city','composition_city_medians.svg')]:
    rs=[r for r in comps if r['geography_level']==lev and num(r['median_reported_percent']) is not None]; rs.sort(key=lambda r:num(r['median_reported_percent']),reverse=True)
    w=900; h=100+29*len(rs); left=330; plot=410; mx=max(num(r['median_reported_percent']) for r in rs) or 1; s=title_svg(w,h,'Waste composition median: '+lev,'Unweighted median; reported years and definitions differ.')
    for i,r in enumerate(rs):
        v=num(r['median_reported_percent']); y=78+i*29; lab=r['category_variable'].replace('composition_msw_','').replace('_percent','').replace('_',' ')
        s.extend([f'<text x="{left-10}" y="{y+14}" text-anchor="end" font-family="Arial" font-size="11" fill="#263746">{esc(lab)}</text>',f'<rect x="{left}" y="{y}" width="{plot*v/mx:.1f}" height="18" rx="3" fill="#e09a36"/>',f'<text x="{left+plot*v/mx+7:.1f}" y="{y+14}" font-family="Arial" font-size="10" fill="#263746">{v:.1f}% (n={r["records_with_value"]})</text>'])
    s.append('</svg>'); (FIG/name).write_text('\n'.join(s),encoding='utf8')

first,last=projection_summary[0],projection_summary[-1]
vals=[num(r['sum_country_projected_tonnes_per_year'])/1e9 for r in projection_summary]; ymax=max(vals)*1.15
w,h=760,370; s=title_svg(w,h,'World Bank modeled global municipal waste projections','Sum of country/economy modeled projections; billion tonnes/year, not observations.')
x0,x1,y0,y1=95,700,100,295; coords=[]
for i,r in enumerate(projection_summary):
    x=x0+i*(x1-x0)/(len(projection_summary)-1); v=num(r['sum_country_projected_tonnes_per_year'])/1e9; y=y1-v/ymax*(y1-y0); coords.append((x,y,r['projection_year'],v))
s.append('<polyline fill="none" stroke="#547da8" stroke-width="3" points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y,_,_ in coords)+'"/>')
for x,y,year,v in coords:s.extend([f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#547da8"/>',f'<text x="{x:.1f}" y="{y-12:.1f}" text-anchor="middle" font-family="Arial" font-size="11" fill="#263746">{v:.2f}B</text>',f'<text x="{x:.1f}" y="{y1+22}" text-anchor="middle" font-family="Arial" font-size="11" fill="#52616b">{year}</text>'])
s.append('<text x="28" y="350" font-family="Arial" font-size="10" fill="#64737e">Source: World Bank What a Waste 3.0 modeled projection series.</text></svg>'); (FIG/'world_bank_projection_global.svg').write_text('\n'.join(s),encoding='utf8')

foodc=next(r for r in comps if r['geography_level']=='country/economy' and r['category_variable']=='composition_msw_food_organic_waste_percent'); plasticc=next(r for r in comps if r['geography_level']=='country/economy' and r['category_variable']=='composition_msw_plastic_percent')
foodv=next(r for r in comps if r['geography_level']=='city' and r['category_variable']=='composition_msw_food_organic_waste_percent'); plasticv=next(r for r in comps if r['geography_level']=='city' and r['category_variable']=='composition_msw_plastic_percent')
topc=eligible[:5]; topv=city_eligible[:5]
tc='; '.join(f"{r['country_name']} ({num(r['kg_per_capita_per_day']):.2f}, {r['reference_year']})" for r in topc)
tv='; '.join(f"{r['city_name']}, {r['country_name']} ({num(r['kg_per_capita_per_day']):.2f}, {r['reference_year']})" for r in topv)
ttc='; '.join(f"{r['country_name']} ({num(r['generated_tonnes_per_year'])/1e6:.1f}M tonnes, {r['reference_year']})" for r in country_tonnage[:5])
ttv='; '.join(f"{r['city_name']}, {r['country_name']} ({num(r['generated_tonnes_per_year'])/1e6:.2f}M tonnes, {r['reference_year']})" for r in city_tonnage[:5])
regional_pc=sorted([r for r in regional if r['indicator']=='kg_per_capita_per_day' and num(r['median']) is not None],key=lambda r:num(r['median']),reverse=True)
regional_text='; '.join(f"{r['region']} {num(r['median']):.2f} kg/osoba/dan (n={r['records_with_numeric_value']})" for r in regional_pc)
growth=(num(last['sum_country_projected_tonnes_per_year'])/num(first['sum_country_projected_tonnes_per_year'])-1)*100
report=f'''# Globalna analiza What a Waste 3.0 — države i gradovi\n\n**Obuhvat:** svih {len(country)} zapisa država/ekonomija i svih {len(city)} gradskih zapisa iz zvaničnih radnih svezaka. Baza pokriva generisanje, sastav, sakupljanje, tretman/odlaganje, institucionalne podatke i projekcije. Svjetska banka navodi da definicije i kvalitet pojedinačnih izvora mogu varirati.\n\n## Pripremljeni podaci\n\n- [Poređenje svih država/ekonomija](country_comparison_all.csv) i [svih gradova](city_comparison_all.csv)\n- [Dugi format indikatora država](country_indicators_global_long.csv) i [gradova](city_indicators_global_long.csv), uključujući izvor, URL, godinu mjerenja i prazna polja\n- [Medijane sastava](composition_distribution_global.csv), [regionalno poređenje](regional_country_comparison.csv), [profil kvaliteta](global_quality_profile.json)\n- [Projekcije po državi](country_projections_all.csv) i [globalna suma projekcija](world_projection_summary.csv)\n\n## Poređenje država i gradova\n\nGodišnja tonaža je brojčano dostupna za {quality['country_numeric_annual_tonnage']}/{len(country)} državnih/ekonomskih zapisa, a per capita podatak za {quality['country_numeric_per_capita']}/{len(country)}. Najviši prijavljeni per capita zapisi su: {tc}. To su najviši zapisi u bazi, ne istovremeno mjerenje svih zemalja; reference years i mjerni obuhvat se razlikuju.\n\nGradska tonaža je brojčano dostupna za {quality['city_numeric_annual_tonnage']}/{len(city)}, per capita za {quality['city_numeric_per_capita']}/{len(city)}. Najviši gradski zapisi: {tv}. Rangove čitati uz godinu i provenance u tabeli. Gradove ne sabiram kao „svjetski total“: gradski podaci se mogu preklapati s nacionalnim i nijesu reprezentativni uzorak.\n\n![Države per capita](figures/countries_per_capita_top15.svg)\n\n![Gradovi per capita](figures/cities_per_capita_top15.svg)\n\nPo ukupnoj godišnjoj tonaži, najveći nacionalni zapisi su: {ttc}. Najveći gradski zapisi su: {ttv}. To nijesu rangovi zagađenja niti istovremeni poređaji: tonaža zavisi od populacije, godine i definicije, a gradski i nacionalni obuhvati se razlikuju.\n\nRegionalne medijane dostupnih per capita zapisa: {regional_text}. Uzorci su neuravnoteženi po broju država (Sjeverna Amerika ima n=3), pa su ovo opisni rezultati, ne pouzdan regionalni rang.\n\n![Ukupna tonaža — države](figures/countries_total_tonnage_top15.svg)\n\n![Ukupna tonaža — gradovi](figures/cities_total_tonnage_top15.svg)\n\n## Tipovi i sastav otpada\n\nMedijana prijavljenog udjela hrane/organike u državnim zapisima je **{num(foodc['median_reported_percent']):.1f}%** (n={foodc['records_with_value']}/{len(country)}), plastike **{num(plasticc['median_reported_percent']):.1f}%** (n={plasticc['records_with_value']}/{len(country)}). U gradovima je medijana hrane/organike **{num(foodv['median_reported_percent']):.1f}%** (n={foodv['records_with_value']}/{len(city)}), plastike **{num(plasticv['median_reported_percent']):.1f}%** (n={plasticv['records_with_value']}/{len(city)}). Svih 13 harmonizovanih kategorija uključuje: hranu/organiku, staklo, metal, papir/karton, plastiku, gumu/kožu, drvo, zeleni otpad, tekstil, e-otpad (WEEE), opasan otpad, pelene/higijenu i ostalo.\n\nOvo su **neponderisane medijane** raspoloživih udjela. Svaki zapis ima istu težinu; zato ovo nije procjena udjela materijala u ukupnoj svjetskoj masi otpada. Praznine nijesu nule i vrijednosti nijesu pre-normalizovane.\n\n![Medijane sastava — države](figures/composition_country_medians.svg)\n\n![Medijane sastava — gradovi](figures/composition_city_medians.svg)\n\nDugi formati uključuju i pokazatelje sakupljanja, tretmana/odlaganja, nesakupljenog otpada i prijavljene nekomunalne tokove (građevinski, e-otpad, opasan, industrijski, rudarski, poljoprivredni i medicinski). Dostupnost se razlikuje po polju. Kategorije tretmana se ne sabiraju u jednu svjetsku stopu jer se njihove definicije i obuhvati razlikuju.\n\n## Buduće godine: projekcije Svjetske banke\n\nZbir nacionalnih/ekonomskih projekcija raste sa **{num(first['sum_country_projected_tonnes_per_year'])/1e9:.2f} milijardi tona godišnje** u {first['projection_year']} na **{num(last['sum_country_projected_tonnes_per_year'])/1e9:.2f} milijardi** u {last['projection_year']} (**+{growth:.1f}%**). Projekcija stanovništva pokriva svih {len(country)} redova. Ovo su **World Bank modelirane projekcije**, ne buduća mjerenja i ne EcoSmart model. Projekcije za 2022, 2030, 2040. i 2050. dostupne su i po zemlji.\n\n![Svjetska projekcija](figures/world_bank_projection_global.svg)\n\nWhat a Waste country podaci daju pojedinačne referentne zapise, ne kontinuiranu istorijsku seriju. Zato ne predstavljam novu ML prognozu kao pouzdanu bez dodatnih godišnjih podataka i testiranja na ranijim godinama.\n\n## Kvalitet i tumačenje\n\n- Referentne godine državnih zapisa obuhvataju {quality['country_reference_year_min']}–{quality['country_reference_year_max']}; gradskih {quality['city_reference_year_min']}–{quality['city_reference_year_max']}. Mjerna godina pojedinog indikatora može biti drugačija i sačuvana je u dugom formatu.\n- Četiri nulte per capita vrijednosti bez referentne godine (Benin, Burundi, Čad, Džibuti) ostaju u podacima, ali su isključene iz rangiranja.\n- Vrijednost gradske tonaže sa hiljadarskim zarezom normalizuje se za analizu; originalni unos ostaje u `raw_source_value`.\n- Sastav koristi izvorne prijavljene procente; prikaz udjela do 1 pretvoren je u procenat. Praznine ostaju praznine.\n- Ukupna tonaža, sastav i gradski/nacionalni pokazatelji mogu imati različite izvore, godine i tačke mjerenja.\n\n## Osvježavanje baze\n\n`python3 scripts/refresh_waw3.py` provjerava zvanične WB radne sveske, arhivira promijenjene verzije i ponovo pravi očišćene tabele, globalne/regionalne analize, grafike i izvještaje. U Codex-u je podešena aktivna dnevna lokalna provjera u 06:00; osvježavanje se pokreće samo ako se promijeni fajl.\n\n### Izvori\n\n- [World Bank What a Waste Global Database](https://datacatalog.worldbank.org/search/dataset/0039597/what-a-waste-global-database)\n- [World Bank What a Waste 3.0 report](https://documents1.worldbank.org/curated/en/099031926140025768/pdf/P501986-ef2864e0-591b-4258-9e00-75af80be0e56.pdf)\n- [World Bank projections methodology](https://documents1.worldbank.org/curated/en/099012226144066731/pdf/P501760-3b7d1207-e3ae-4d74-b42b-62a4630738ec.pdf)\n'''
(OUT/'global_analysis_report.md').write_text(report,encoding='utf8')
print(f"Global analysis complete: {len(country)} countries/economies, {len(city)} cities; {len(clong)} country indicators, {len(vlong)} city indicators; projections through {last['projection_year']}.")
