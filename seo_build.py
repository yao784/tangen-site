#!/usr/bin/env python3
"""Rebuild everything search engines read, from the rug data in index.html:
  - the crawlable rug list and structured data inside index.html
  - one page per rug at rugs/<sku>/index.html (a copy of index.html with that rug's own title, description and preview)
  - a preview image per rug at images/<SKU>/og.jpg
  - sitemap.xml and robots.txt
Run after ANY change to index.html or a rug's photos:  python3 seo_build.py"""
import json, subprocess, html, re, datetime, pathlib, shutil
from PIL import Image
ROOT=pathlib.Path(__file__).parent; SITE="https://tangencollection.co"; SITE_TITLE="TANGEN · Tibetan Rug Collection"
js=r"""const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf('const REGIONS='),b=s.indexOf('/* ===== END DATA');
console.log(eval(s.slice(a,b)+'\n;JSON.stringify({REGIONS,ITEMS})'));"""
d=json.loads(subprocess.check_output(['node','-e',js,str(ROOT/'index.html')]))
R,I=d['REGIONS'],d['ITEMS']
e=lambda t:html.escape(str(t),quote=True)
clean=lambda u:u.split('?')[0]
url=lambda i:f"{SITE}/rugs/{i['id'].lower()}/"
kind=lambda i:f"Tibetan {i['cat']} rug"
def facts(i):
    return " · ".join(x for x in [kind(i),R[i['region']]['n'],i.get('year',''),i.get('size',''),i.get('material','')] if x)
def short(t,n=155):
    if len(t)<=n: return t
    t=t[:n].rsplit(' ',1)[0].rstrip(',;:'); return t+'…'
def article(i,full=False):
    imgs=i['imgs'] if full else [i['img']]
    pics="".join(f'<img src="{e(clean(u))}" alt="{e(i["title"])}, {e(kind(i))}, photo {k+1}" loading="lazy" width="300" height="400">' for k,u in enumerate(imgs))
    h=f'<h2>{e(i["title"])}</h2>' if full else f'<h3><a href="/rugs/{i["id"].lower()}/">{e(i["title"])}</a></h3>'
    return f'<article>{h}<p>{e(facts(i))}</p><p>{e(i["desc"])}</p>{pics}</article>'
def put(s,tag,body):
    a,b=f'<!--SEO:{tag}:START-->',f'<!--SEO:{tag}:END-->'
    assert a in s, tag
    return re.sub(re.escape(a)+'.*?'+re.escape(b),lambda m:a+body+b,s,flags=re.S)
def head(s,title,desc,canon,img,alt):
    s=re.sub(r'<title>.*?</title>',lambda m:f'<title>{e(title)}</title>',s,count=1)
    for pat,val in [(r'(<meta name="description" content=")[^"]*',desc),(r'(<link rel="canonical" href=")[^"]*',canon),
                    (r'(<meta property="og:title" content=")[^"]*',title),(r'(<meta property="og:description" content=")[^"]*',desc),
                    (r'(<meta property="og:url" content=")[^"]*',canon),(r'(<meta property="og:image" content=")[^"]*',img),
                    (r'(<meta property="og:image:alt" content=")[^"]*',alt),(r'(<meta name="twitter:title" content=")[^"]*',title),
                    (r'(<meta name="twitter:description" content=")[^"]*',desc),(r'(<meta name="twitter:image" content=")[^"]*',img)]:
        s,n=re.subn(pat,lambda m:m.group(1)+e(val),s,count=1); assert n==1,pat
    return s
src=(ROOT/'index.html').read_text()
HOME_DESC="TANGEN is a curated collection of vintage Tibetan rugs, from hand-knotted Drumtze to strip-woven Tsutruk, each photographed front and back and mapped to its region."
org={"@context":"https://schema.org","@type":"Organization","name":"TANGEN","url":SITE+"/","logo":SITE+"/images/logo.png","description":"A curated collection of vintage Tibetan rugs."}
# ---- homepage
home=head(src,SITE_TITLE,HOME_DESC,SITE+"/",SITE+"/images/og.jpg","Five Tibetan rugs from the TANGEN collection on black")
ld=[org,{"@context":"https://schema.org","@type":"WebSite","name":SITE_TITLE,"url":SITE+"/"},
    {"@context":"https://schema.org","@type":"ItemList","name":"TANGEN Tibetan rug collection","itemListElement":[{"@type":"ListItem","position":k+1,"url":url(i),"name":i["title"]} for k,i in enumerate(I)]}]
home=put(home,'LD','<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False)+'</script>')
home=put(home,'LIST','<noscript><section class="seo-list"><h2>The collection</h2>\n'+"\n".join(article(i) for i in I)+'\n</section></noscript>')
(ROOT/'index.html').write_text(home)
# ---- one page and one preview image per rug
shutil.rmtree(ROOT/'rugs',ignore_errors=True)
for i in I:
    o=Image.new('RGB',(1200,630),(0,0,0)); im=Image.open(ROOT/clean(i['img'])).convert('RGBA')
    bb=im.split()[3].point(lambda v:255 if v>20 else 0).getbbox(); c=im.crop(bb) if bb else im; c.thumbnail((1100,590),Image.LANCZOS)
    o.paste(c,((1200-c.width)//2,(630-c.height)//2),c); o.save(ROOT/'images'/i['id']/'og.jpg',quality=86)
    title=f"{i['title']} · {kind(i).replace(' rug',' Rug')} | TANGEN"; desc=short(i['desc'])
    pg=head(home,title,desc,url(i),f"{SITE}/images/{i['id']}/og.jpg",f"{i['title']}, {kind(i)}")
    art={"@context":"https://schema.org","@type":"VisualArtwork","name":i["title"],"url":url(i),"description":i["desc"],
         "artform":"Rug","artMedium":i.get("material",""),"image":[SITE+"/"+clean(u) for u in i["imgs"]],"identifier":i["id"],
         "locationCreated":{"@type":"Place","name":R[i['region']]['n']}}
    art={k:v for k,v in art.items() if v}
    if i.get("year"): art["dateCreated"]=i["year"]
    m=re.match(r'(\d+) × (\d+) cm',i.get('size',''))
    if m: art["width"]={"@type":"QuantitativeValue","value":int(m.group(1)),"unitCode":"CMT"}; art["height"]={"@type":"QuantitativeValue","value":int(m.group(2)),"unitCode":"CMT"}
    crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"TANGEN","item":SITE+"/"},
        {"@type":"ListItem","position":2,"name":i["title"],"item":url(i)}]}
    pg=put(pg,'LD','<script type="application/ld+json">'+json.dumps([org,art,crumbs],ensure_ascii=False)+'</script>')
    others="".join(f'<li><a href="/rugs/{x["id"].lower()}/">{e(x["title"])}</a> · {e(kind(x))}</li>' for x in I if x is not i)
    pg=put(pg,'LIST',f'<noscript><section class="seo-list">{article(i,True)}<h3>More from the collection</h3><ul>{others}</ul><p><a href="/">Back to TANGEN</a></p></section></noscript>')
    out=ROOT/'rugs'/i['id'].lower(); out.mkdir(parents=True); (out/'index.html').write_text(pg)
# ---- sitemap and robots
today=datetime.date.today().isoformat()
def imgtags(i): return "".join(f'<image:image><image:loc>{SITE}/{e(clean(u))}</image:loc></image:image>' for u in i['imgs'])
urls=[f'<url><loc>{SITE}/</loc><lastmod>{today}</lastmod></url>']+[f'<url><loc>{url(i)}</loc><lastmod>{today}</lastmod>{imgtags(i)}</url>' for i in I]
(ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+"\n".join(urls)+'\n</urlset>\n')
(ROOT/'robots.txt').write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
print(f"SEO rebuilt: home + {len(I)} rug pages, {sum(len(i['imgs']) for i in I)} photos in sitemap")
