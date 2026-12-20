#!/usr/bin/env python3
"""Build a Netlify-ready TANGEN site folder from the live artifact index.html.
Usage: build_netlify.py <live.html> <outdir>
Every embedded image is written out byte-for-byte (no re-encoding) and the page
points at the file instead. The inquiry form is switched to Netlify Forms."""
import re, sys, os, base64, hashlib, shutil

src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
if os.path.exists(out):
    shutil.rmtree(out)
os.makedirs(os.path.join(out, "images"))

def write(rel, data):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data)

URI = r'data:image/([a-z+]+);base64,([A-Za-z0-9+/=]+)'
manifest = []

# 1. Rug photo arrays and thumbnails in the DATA section
def rep_const(m):
    kind, code, body = m.group(1), m.group(2), m.group(3)
    folder = code[0] + "-" + code[1:]          # D004 -> D-004
    n = [0]
    def rep_uri(u):
        n[0] += 1
        ext = u.group(1).replace("jpeg", "jpg")
        data = base64.b64decode(u.group(2))
        name = f"{n[0]}.{ext}" if kind == "IMG" else f"thumb.{ext}"
        rel = f"images/{folder}/{name}"
        write(rel, data)
        manifest.append((rel, len(data), hashlib.sha256(data).hexdigest()))
        return rel
    return f"const {kind}_{code}=" + re.sub(URI, rep_uri, body)

s = re.sub(r'const (IMG|THUMB)_([A-Z][0-9]+)=(\[[^\]]*\]|"[^"]*")', rep_const, s)

# 2. Remaining images (logo / rail dot). Identical images share one file.
seen = {}
def rep_other(u):
    data = base64.b64decode(u.group(2))
    h = hashlib.sha256(data).hexdigest()
    if h not in seen:
        rel = "images/logo.png" if not seen else f"images/asset{len(seen)}.{u.group(1)}"
        write(rel, data)
        manifest.append((rel, len(data), h))
        seen[h] = rel
    return seen[h]
s = re.sub(URI, rep_other, s)
assert "data:image" not in s

# 3. Drop the outer wrapper document the artifact host added; keep its two
#    rules that still matter so rendering is unchanged.
i = s.find("<!DOCTYPE html>")
assert i > 0
s = s[i:]
s = re.sub(r'\n</body></html>\s*$', "\n", s.rstrip() + "\n")
assert s.rstrip().endswith("</html>")
s = s.replace("<style>\n:root{", "<style>\nimg{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}\n:root{", 1)
# search meta -> standard description; favicon from the logo
s = s.replace('<meta name="claude:search" content=', '<meta name="description" content=', 1)
s = s.replace('<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
              '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<link rel="icon" href="images/logo.png">', 1)

# 4. Inquiry form -> Netlify Forms
old_form = '<form id="inqf" novalidate>'
assert old_form in s
s = s.replace(old_form,
  '<form id="inqf" name="inquiry" method="POST" data-netlify="true" netlify-honeypot="bot-field" novalidate>\n'
  '          <input type="hidden" name="form-name" value="inquiry">\n'
  '          <p hidden><label>Leave this empty: <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>', 1)

a = s.index("/* ---- Inquiry form:")
b = s.index('inqF.addEventListener("submit"')
s = s[:a] + '''/* ---- Inquiry form: sent to Netlify Forms (form "inquiry"); see Netlify > Forms ---- */
const inqF=$("#inqf"),inqM=$("#inqm"),inqB=inqF.querySelector(".inqsub");
const inqT=(p,ms)=>Promise.race([p,new Promise(r=>setTimeout(()=>r(null),ms))]);
async function inqSave(){
  const body=new URLSearchParams(new FormData(inqF)).toString();
  const r=await fetch("/",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body});
  if(!r.ok)throw "off";
  return true;
}
''' + s[b:]
old_call = 'const ok=await inqT(inqSave({...d,at:new Date().toISOString()}),20000);'
assert old_call in s
s = s.replace(old_call, 'const ok=await inqT(inqSave(),20000);', 1)
assert "claude.use" not in s and "window.claude" not in s

open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(s)
for rel, n, h in manifest:
    print(rel, n, h[:12])
print("index.html", len(s.encode()))
