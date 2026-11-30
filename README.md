# EcoSmart AI — demo za pregled i poređenje komunalnog otpada

Demo aplikacija za pregled i poređenje komunalnog čvrstog otpada (MSW) po državama, ekonomijama i gradovima.
Izvor podataka je **World Bank — What a Waste 3.0 Global Database**:
https://datacatalog.worldbank.org/search/dataset/0039597/what-a-waste-global-database
(radne sveske ažurirane 11. 3. 2026).

## Gdje je kod

| Fajl | Šta sadrži |
|---|---|
| [`app/template.html`](app/template.html) | Izvorni kod interfejsa: HTML, CSS i JavaScript (navigacija, grafikoni, mapa, model, scenariji) |
| [`scripts/build_app_data.py`](scripts/build_app_data.py) | Python: priprema podataka iz CSV-ova, regresioni model (BDP → otpad) sa unakrsnom provjerom, izgradnja `app/index.html` |
| [`app/index.html`](app/index.html) | Gotova aplikacija (generisana: `template.html` + ugrađeni podaci) |
| [`app/data/ecosmart_data.json`](app/data/ecosmart_data.json) | Podaci koje aplikacija koristi (generisano) |
| `results/global/`, `data/processed/` | Obrađeni podaci What a Waste 3.0, rječnici podataka i izvještaji o kvalitetu |

Tehnologije: HTML/CSS/JavaScript bez okvira, [Leaflet](https://leafletjs.com) za mapu, Python 3 (samo standardna biblioteka) za obradu podataka i model.

## Pokretanje

**Najjednostavnije:** otvorite `app/index.html` dvoklikom u pretraživaču (Chrome, Firefox, Safari, Edge).
Podaci su ugrađeni u stranicu, pa server i internet nijesu potrebni. Bez interneta se koristi sistemski font
umjesto Google Fonts fontova; sve ostalo radi isto.

**Preko lokalnog servera** (ako pretraživač blokira lokalne fajlove):

```bash
cd app
python3 -m http.server 8000
# zatim otvorite http://localhost:8000
```

**Ponovna izgradnja podataka** (nakon osvježavanja CSV fajlova u `results/global/`):

```bash
python3 scripts/build_app_data.py
```

Skripta koristi samo standardnu Python 3 biblioteku. Pravi `app/data/ecosmart_data.json` i `app/index.html`
iz `app/template.html`. Ako se baza osvježi postojećom skriptom `scripts/refresh_waw3.py` iz glavnog projekta,
nakon nje pokrenite ovu skriptu.

## Kako se koristi

Navigacija je u lijevom meniju (na telefonu gore):

- **Pregled** — izaberite jednu teritoriju (polje „Teritorija“). Prikazuju se 4 ključna broja (ukupno godišnje, po stanovniku,
  sakupljanje, reciklaža), sastav otpada (krug), projekcija SB do 2050, poređenje sa medijanom regiona i način zbrinjavanja.
  Dugme „U poređenje“ dodaje teritoriju u poređenje.
- **Poređenje** — do 6 lokacija: kartice, trake po stanovniku i ukupno, detaljna tabela sa izvorima (sklopljena).
- **Sastav otpada** — 13 kategorija za izabrane lokacije i globalne medijane (države ili gradovi).
- **Regioni i rang** — regionalne medijane i rang lista zapisa sa godinom (filter po regionu).
- **Mapa** — interaktivna Leaflet mapa država obojenih po izabranom pokazatelju (po stanovniku, ukupno, sakupljanje,
  reciklaža). Prelaz mišem prikazuje vrijednost i godinu, klik otvara panel sa izvorom i dugmadima za Pregled i Poređenje.
  Mapa učitava biblioteku Leaflet i granice država (Natural Earth preko paketa Datamaps) sa interneta; bez interneta
  prikazuje poruku, a svi ostali odjeljci rade.
- **Sakupljanje i tretman** — obuhvat sakupljanja, tretman/odlaganje i nekomunalni tokovi.
- **Projekcije 2050.** — modelirane projekcije Svjetske banke, posebno označene ljubičastom bojom.
- **Naša projekcija** (EcoSmart model) — sopstvena projekcija do 2050. upoređena sa projekcijom SB. Model je regresija
  ln(kg/os/dan) = a + b × ln(BDP po stanovniku), naučena na 197 država (BDP iz radne sveske, WB WDI). Projekcija polazi
  od prijavljene vrijednosti države i raste sa izabranim rastom BDP-a (klizač); stanovništvo je iz projekcije SB.
  Stranica prikazuje i tabelu osjetljivosti (0–4 % rasta), grafikon modela sa svim državama i tačnost provjerenu
  izostavljanjem jedne po jedne države (leave-one-out: R², prosječna greška).
- **Očekivano naspram stvarnog** — za svaku državu model kaže koliko otpada „očekuje“ za njen BDP i koliko prijavljena
  vrijednost odstupa (na stranici Naša projekcija i na Mapi, dugme „Odstupanje“).
- **Scenariji** — klizači za rast stanovništva, promjenu otpada po stanovniku, početnu stopu i cilj reciklaže i
  godinu cilja. Grafikon pokazuje reciklirani dio i ostale tokove do 2050, uz liniju projekcije SB.
- **O podacima** — izvor, obuhvat, ograničenja, datum i datoteke.

Klik na „Izvor →“ ili na bilo koju vrijednost u tabeli otvara bočni panel sa izvorom, godinom mjerenja i napomenom.
Izbor lokacija pamti se u pretraživaču.

## Pravila prikaza

- Nedostajuće vrijednosti su **„Nije dostupno“**, nikada nula. Ništa se ne popunjava niti procjenjuje.
- Prijavljeni/referentni podaci i **projekcije Svjetske banke** su odvojeni (posebna boja i oznaka „Projekcija SB“).
  Rezultati modela EcoSmart AI (naša projekcija, očekivano vs stvarno, scenariji) imaju treću, zelenu oznaku „EcoSmart“
  i nikad se ne miješaju sa podacima ni sa projekcijama SB.
- Gradski podaci se ne sabiraju u svjetski zbir. Svjetski zbir projekcija je samo zbir nacionalnih projekcija.
- Rang lista uključuje samo zapise sa vrijednošću i godinom, uz napomenu da se godine i metode razlikuju.
- Procenti zapisani kao udio (0–1) prikazuju se kao 0–100 %.
- Per capita 0 bez godine i izvora (Benin, Burundi, Čad, Džibuti) prikazuje se kao „Nije dostupno“.
- Valparaíso: obuhvat sakupljanja 94,6 ima nejasnu skalu; prikazan je izvorno, označen i ne ulazi u grafikone.
- Zbir kategorija sastava daleko od 100 % (npr. Bogotá ≈ 200 %) označen je upozorenjem.

## Datoteke

| Putanja | Sadržaj |
|---|---|
| `app/index.html` | Aplikacija (podaci ugrađeni) |
| `app/template.html` | Izvorni kod interfejsa (bez podataka) |
| `app/data/ecosmart_data.json` | Podaci koje aplikacija koristi |
| `scripts/build_app_data.py` | Pravi JSON i `index.html` iz obrađenih CSV-ova |
| `results/global/country_comparison_all.csv`, `city_comparison_all.csv` | Osnovni pokazatelji i referentne godine |
| `results/global/country_indicators_global_long.csv`, `city_indicators_global_long.csv` | Svi pokazatelji sa izvorom, URL-om i godinom mjerenja |
| `results/global/country_projections_all.csv`, `world_projection_summary.csv` | Projekcije Svjetske banke |
| `results/global/regional_country_comparison.csv`, `composition_distribution_global.csv` | Regionalne i globalne medijane |
| `results/global/global_quality_profile.json`, `global_analysis_report.md` | Profil kvaliteta i izvještaj |
| `data/processed/` | Očišćeni skupovi, rječnici podataka, codebook-ovi izvora, izvještaj o kvalitetu |

Napomena: u `regional_country_comparison.csv` kolona `unit` za red `kg_per_capita_per_day` piše `tonnes/year`;
vrijednosti su kg po osobi dnevno i aplikacija ih tako i prikazuje.
