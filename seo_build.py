#!/usr/bin/env python3
"""Rebuild the SEO parts of index.html, plus sitemap.xml and robots.txt, from the rug data.
Run after adding or editing a rug:  python3 seo_build.py"""
import json, subprocess, html, re, datetime, pathlib
ROOT=pathlib.Path(__file__).parent; SITE="https://tangencollection.co"
js=r"""const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf('const REGIONS='),b=s.indexOf('/* ===== END DATA');
console.log(eval(s.slice(a,b)+'\n;JSON.stringify({REGIONS,ITEMS})'));"""
d=json.loads(subprocess.check_output(['node','-e',js,str(ROOT/'index.html')]))
R,I=d['REGIONS'],d['ITEMS']
e=lambda t:html.escape(str(t),quote=True)
clean=lambda u:u.split('?')[0]
def facts(i):
    f=[f"Tibetan {i['cat']} rug",R[i['region']]['n'],i.get('year',''),i.get('size',''),i.get('material','')]
    return " · ".join(x for x in f if x)
# crawlable list for browsers without JavaScript
arts="\n".join(f'<article><h3>{e(i["title"])}</h3><p>{e(facts(i))}</p><p>{e(i["desc"])}</p>'
               f'<img src="{e(clean(i["img"]))}" alt="{e(i["title"])}, {e(facts(i).split(" · ")[0])}" loading="lazy" width="300" height="400"></article>' for i in I)
listing=f'<noscript><section class="seo-list"><h2>The collection</h2>\n{arts}\n</section></noscript>'
ld=[{"@context":"https://schema.org","@type":"Organization","name":"TANGEN","url":SITE+"/","logo":SITE+"/images/logo.png",
     "description":"A curated collection of vintage Tibetan rugs."},
    {"@context":"https://schema.org","@type":"WebSite","name":"TANGEN · Tibetan Rug Collection","url":SITE+"/"}]
ldtag='<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False)+'</script>'
s=(ROOT/'index.html').read_text()
def put(s,tag,body):
    a,b=f'<!--SEO:{tag}:START-->',f'<!--SEO:{tag}:END-->'
    return re.sub(re.escape(a)+'.*?'+re.escape(b),lambda m:a+body+b,s,flags=re.S)
s=put(s,'LD',ldtag); s=put(s,'LIST',listing)
(ROOT/'index.html').write_text(s)
today=datetime.date.today().isoformat()
imgs="".join(f'<image:image><image:loc>{SITE}/{e(clean(u))}</image:loc><image:title>{e(i["title"])}</image:title></image:image>' for i in I for u in i['imgs'])
(ROOT/'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n<url><loc>{SITE}/</loc><lastmod>{today}</lastmod>{imgs}</url>\n</urlset>\n')
(ROOT/'robots.txt').write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
print(f"SEO rebuilt: {len(I)} rugs, {sum(len(i['imgs']) for i in I)} photos in sitemap")
