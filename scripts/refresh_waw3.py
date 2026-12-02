#!/usr/bin/env python3
"""Check official World Bank What a Waste files and rebuild only on change."""
from __future__ import annotations
import argparse, hashlib, html.parser, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CATALOG='https://datacatalog.worldbank.org/search/dataset/0039597/what-a-waste-global-database'
FALLBACK={
 'country':('What_a_Waste_3.0_COUNTRY_Dataset_&_Codebook.xlsx','https://datacatalogfiles.worldbank.org/ddh-published/0039597/DR0095901/What_a_Waste_3.0_COUNTRY_Dataset_%26_Codebook.xlsx'),
 'city':('What_a_Waste_3.0_CITY_Dataset_&_Codebook.xlsx','https://datacatalogfiles.worldbank.org/ddh-published/0039597/DR0095900/What_a_Waste_3.0_CITY_Dataset_%26_Codebook.xlsx'),
}
class Links(html.parser.HTMLParser):
    def __init__(self): super().__init__(); self.href=None; self.txt=''; self.items=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a': self.href=dict(attrs).get('href'); self.txt=''
    def handle_data(self,data):
        if self.href is not None: self.txt+=data
    def handle_endtag(self,tag):
        if tag=='a' and self.href is not None:
            self.items.append((self.txt.strip(),urllib.parse.urljoin(CATALOG,self.href))); self.href=None; self.txt=''
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def fetch(url,dest):
    req=urllib.request.Request(url,headers={'User-Agent':'EcoSmart-WhatAWaste-Refresh/1.0'})
    with urllib.request.urlopen(req,timeout=120) as resp, dest.open('wb') as out:
        shutil.copyfileobj(resp,out); return {'url':resp.geturl(),'last_modified':resp.headers.get('Last-Modified',''),'etag':resp.headers.get('ETag',''),'content_length':resp.headers.get('Content-Length','')}
def validate_xlsx(p,kind):
    with zipfile.ZipFile(p) as z:
        if z.testzip() is not None: raise ValueError(f'Invalid XLSX zip: {p.name}')
        wb=z.read('xl/workbook.xml').decode('utf-8','replace')
        expected='Country dataset' if kind=='country' else 'City dataset'
        if expected not in wb or 'Codebook' not in wb: raise ValueError(f'Expected data/codebook sheets missing in {p.name}')
        if p.stat().st_size<100_000: raise ValueError(f'Unexpectedly small workbook: {p.name}')
def run_pipeline():
    for name in ('prepare_waw3.py','prepare_comparison_results.py','analyze_waw3.py','analyze_global_waw3.py'):
        subprocess.run([sys.executable,str(ROOT/'scripts'/name)],cwd=ROOT,check=True)
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--force',action='store_true',help='rebuild analysis even if file hashes are unchanged'); args=ap.parse_args()
    raw=ROOT/'data'/'raw'; raw.mkdir(parents=True,exist_ok=True)
    archive=ROOT/'data'/'archive'/'what-a-waste-3.0'; archive.mkdir(parents=True,exist_ok=True)
    logs=ROOT/'results'/'logs'; logs.mkdir(parents=True,exist_ok=True)
    statefile=logs/'refresh_history.json'; history=json.loads(statefile.read_text()) if statefile.exists() else {'checks':[]}
    links={}; catalog_modified=''
    try:
        req=urllib.request.Request(CATALOG,headers={'User-Agent':'EcoSmart-WhatAWaste-Refresh/1.0'})
        with urllib.request.urlopen(req,timeout=45) as resp: page=resp.read().decode('utf-8','replace')
        parser=Links();parser.feed(page)
        for label,url in parser.items:
            low=label.lower()
            if 'country level data' in low and url.lower().endswith('.xlsx'):links['country']=url
            if 'city level data' in low and url.lower().endswith('.xlsx'):links['city']=url
        dates=re.findall(r'(?:Last Updated|last updated)[^A-Za-z0-9]{0,20}([A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})',page)
        catalog_modified=dates[0] if dates else ''
    except Exception as e:
        print(f'Catalog page unavailable; using the official workbook links recorded for this dataset ({e}).',file=sys.stderr)
    for k,(_,url) in FALLBACK.items():links.setdefault(k,url)
    now=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'); staged={}; metadata={}
    with tempfile.TemporaryDirectory(prefix='ecosmart-waw3-') as td:
        tmp=Path(td)
        for kind,(filename,_) in FALLBACK.items():
            target=tmp/filename; metadata[kind]=fetch(links[kind],target); validate_xlsx(target,kind); metadata[kind]['sha256']=sha(target); staged[kind]=target
        old_hash={k:sha(raw/FALLBACK[k][0]) if (raw/FALLBACK[k][0]).exists() else '' for k in FALLBACK}
        changed=[k for k in FALLBACK if old_hash[k]!=metadata[k]['sha256']]
        check={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'catalog_metadata_last_updated':catalog_modified,'files':metadata,'changed_files':changed}
        if not changed and not args.force:
            check['result']='unchanged'; history['checks'].append(check); statefile.write_text(json.dumps(history,indent=2,ensure_ascii=False),encoding='utf8'); print('World Bank source workbooks are unchanged; derived files were not rebuilt.'); return
        for k in changed:
            filename=FALLBACK[k][0]; old=raw/filename
            if old.exists():
                olddir=archive/now; olddir.mkdir(parents=True,exist_ok=True); shutil.copy2(old,olddir/filename)
            shutil.copy2(staged[k],raw/filename)
        try:
            run_pipeline()
        except Exception as e:
            check['result']='source-downloaded-analysis-failed'; check['error']=str(e)
            history['checks'].append(check); statefile.write_text(json.dumps(history,indent=2,ensure_ascii=False),encoding='utf8'); raise
        check['result']='updated' if changed else 'rebuilt-unchanged'; history['checks'].append(check)
        statefile.write_text(json.dumps(history,indent=2,ensure_ascii=False),encoding='utf8')
        print(('Updated source files: '+', '.join(changed)) if changed else 'Rebuilt all outputs from the current source files.')
if __name__=='__main__':main()
