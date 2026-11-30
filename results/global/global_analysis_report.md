# Globalna analiza What a Waste 3.0 — države i gradovi

**Obuhvat:** svih 217 zapisa država/ekonomija i svih 262 gradskih zapisa iz zvaničnih radnih svezaka. Baza pokriva generisanje, sastav, sakupljanje, tretman/odlaganje, institucionalne podatke i projekcije. Svjetska banka navodi da definicije i kvalitet pojedinačnih izvora mogu varirati.

## Pripremljeni podaci

- [Poređenje svih država/ekonomija](country_comparison_all.csv) i [svih gradova](city_comparison_all.csv)
- [Dugi format indikatora država](country_indicators_global_long.csv) i [gradova](city_indicators_global_long.csv), uključujući izvor, URL, godinu mjerenja i prazna polja
- [Medijane sastava](composition_distribution_global.csv), [regionalno poređenje](regional_country_comparison.csv), [profil kvaliteta](global_quality_profile.json)
- [Projekcije po državi](country_projections_all.csv) i [globalna suma projekcija](world_projection_summary.csv)

## Poređenje država i gradova

Godišnja tonaža je brojčano dostupna za 201/217 državnih/ekonomskih zapisa, a per capita podatak za 205/217. Najviši prijavljeni per capita zapisi su: British Virgin Islands (4.18, 2019); Barbados (3.84, 2021); Virgin Islands (US) (3.79, 2011); Bahamas, The (3.48, 2021); Monaco (3.25, 2024). To su najviši zapisi u bazi, ne istovremeno mjerenje svih zemalja; reference years i mjerni obuhvat se razlikuju.

Gradska tonaža je brojčano dostupna za 245/262, per capita za 200/262. Najviši gradski zapisi: Split, Croatia (3.83, 2020); Dubai, United Arab Emirates (2.74, 2023); Seattle, United States (2.73, 2022); Washington DC, United States (2.57, 2022); Tel Aviv, Israel (2.41, 2021). Rangove čitati uz godinu i provenance u tabeli. Gradove ne sabiram kao „svjetski total“: gradski podaci se mogu preklapati s nacionalnim i nijesu reprezentativni uzorak.

![Države per capita](figures/countries_per_capita_top15.svg)

![Gradovi per capita](figures/cities_per_capita_top15.svg)

Po ukupnoj godišnjoj tonaži, najveći nacionalni zapisi su: China (502.6M tonnes, 2022); United States (265.3M tonnes, 2018); India (202.3M tonnes, 2021); Brazil (81.8M tonnes, 2022); Indonesia (55.4M tonnes, 2023). Najveći gradski zapisi su: Shanghai, China (8.90M tonnes, 2022); Moscow, Russian Federation (7.92M tonnes, 2015); Beijing, China (7.41M tonnes, 2022); Istanbul, Türkiye (6.55M tonnes, 2022); Karachi, Pakistan (5.11M tonnes, 2020). To nijesu rangovi zagađenja niti istovremeni poređaji: tonaža zavisi od populacije, godine i definicije, a gradski i nacionalni obuhvati se razlikuju.

Regionalne medijane dostupnih per capita zapisa: N. Amer. 2.25 kg/osoba/dan (n=3); Eur. & Cent. Asia 1.29 kg/osoba/dan (n=58); Mid. East & N. Africa 1.10 kg/osoba/dan (n=20); L. Amer. & the Caribbean 1.03 kg/osoba/dan (n=41); E. Asia & Pacific 0.88 kg/osoba/dan (n=37); Sub-Saharan Africa 0.47 kg/osoba/dan (n=34); S. Asia 0.38 kg/osoba/dan (n=8). Uzorci su neuravnoteženi po broju država (Sjeverna Amerika ima n=3), pa su ovo opisni rezultati, ne pouzdan regionalni rang.

![Ukupna tonaža — države](figures/countries_total_tonnage_top15.svg)

![Ukupna tonaža — gradovi](figures/cities_total_tonnage_top15.svg)

## Tipovi i sastav otpada

Medijana prijavljenog udjela hrane/organike u državnim zapisima je **40.0%** (n=179/217), plastike **12.7%** (n=174/217). U gradovima je medijana hrane/organike **40.2%** (n=200/262), plastike **12.6%** (n=198/262). Svih 13 harmonizovanih kategorija uključuje: hranu/organiku, staklo, metal, papir/karton, plastiku, gumu/kožu, drvo, zeleni otpad, tekstil, e-otpad (WEEE), opasan otpad, pelene/higijenu i ostalo.

Ovo su **neponderisane medijane** raspoloživih udjela. Svaki zapis ima istu težinu; zato ovo nije procjena udjela materijala u ukupnoj svjetskoj masi otpada. Praznine nijesu nule i vrijednosti nijesu pre-normalizovane.

![Medijane sastava — države](figures/composition_country_medians.svg)

![Medijane sastava — gradovi](figures/composition_city_medians.svg)

Dugi formati uključuju i pokazatelje sakupljanja, tretmana/odlaganja, nesakupljenog otpada i prijavljene nekomunalne tokove (građevinski, e-otpad, opasan, industrijski, rudarski, poljoprivredni i medicinski). Dostupnost se razlikuje po polju. Kategorije tretmana se ne sabiraju u jednu svjetsku stopu jer se njihove definicije i obuhvati razlikuju.

## Buduće godine: projekcije Svjetske banke

Zbir nacionalnih/ekonomskih projekcija raste sa **2.33 milijardi tona godišnje** u 2022 na **3.49 milijardi** u 2050 (**+49.5%**). Projekcija stanovništva pokriva svih 217 redova. Ovo su **World Bank modelirane projekcije**, ne buduća mjerenja i ne EcoSmart model. Projekcije za 2022, 2030, 2040. i 2050. dostupne su i po zemlji.

![Svjetska projekcija](figures/world_bank_projection_global.svg)

What a Waste country podaci daju pojedinačne referentne zapise, ne kontinuiranu istorijsku seriju. Zato ne predstavljam novu ML prognozu kao pouzdanu bez dodatnih godišnjih podataka i testiranja na ranijim godinama.

## Kvalitet i tumačenje

- Referentne godine državnih zapisa obuhvataju 2007–2024; gradskih 2001–2024. Mjerna godina pojedinog indikatora može biti drugačija i sačuvana je u dugom formatu.
- Četiri nulte per capita vrijednosti bez referentne godine (Benin, Burundi, Čad, Džibuti) ostaju u podacima, ali su isključene iz rangiranja.
- Vrijednost gradske tonaže sa hiljadarskim zarezom normalizuje se za analizu; originalni unos ostaje u `raw_source_value`.
- Sastav koristi izvorne prijavljene procente; prikaz udjela do 1 pretvoren je u procenat. Praznine ostaju praznine.
- Ukupna tonaža, sastav i gradski/nacionalni pokazatelji mogu imati različite izvore, godine i tačke mjerenja.

## Osvježavanje baze

`python3 scripts/refresh_waw3.py` provjerava zvanične WB radne sveske, arhivira promijenjene verzije i ponovo pravi očišćene tabele, globalne/regionalne analize, grafike i izvještaje. U Codex-u je podešena aktivna dnevna lokalna provjera u 06:00; osvježavanje se pokreće samo ako se promijeni fajl.

### Izvori

- [World Bank What a Waste Global Database](https://datacatalog.worldbank.org/search/dataset/0039597/what-a-waste-global-database)
- [World Bank What a Waste 3.0 report](https://documents1.worldbank.org/curated/en/099031926140025768/pdf/P501986-ef2864e0-591b-4258-9e00-75af80be0e56.pdf)
- [World Bank projections methodology](https://documents1.worldbank.org/curated/en/099012226144066731/pdf/P501760-3b7d1207-e3ae-4d74-b42b-62a4630738ec.pdf)
