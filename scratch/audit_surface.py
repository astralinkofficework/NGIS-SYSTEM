import os, re, glob, json

ROOT = os.getcwd()
# Collect all css files (excluding scratch/ and node_modules, backups)
css_files = []
for dp, dn, fn in os.walk(ROOT):
    rel = os.path.relpath(dp, ROOT)
    if any(x in rel.split(os.sep) for x in ('scratch','node_modules','backups','.git','.workbuddy-ai','.agents','docs','.data')):
        continue
    for f in fn:
        if f.endswith('.css'):
            css_files.append(os.path.join(dp, f))

# Split CSS into rule blocks (simple brace parser at top level)
def blocks(text):
    out=[]; i=0; n=len(text)
    while i<n:
        # skip comments
        if text[i:i+2]=='/*':
            j=text.find('*/', i+2)
            i = (j+2) if j!=-1 else n
            continue
        b=text.find('{', i)
        if b==-1: break
        sel=text[i:b].strip()
        # find matching brace
        depth=1; j=b+1
        while j<n and depth>0:
            if text[j]=='{': depth+=1
            elif text[j]=='}': depth-=1
            j+=1
        body=text[b+1:j-1]
        if sel and not sel.startswith('@'):
            out.append((sel, body))
        i=j
    return out

# Detect tinted fill (background with a color that is NOT pure white/transparent/none)
TINT = re.compile(r'(?:^|;)\s*(?:background|background-color)\s*:\s*([^;!]+)', re.I)
BORDER = re.compile(r'(?:^|;)\s*border(?:-(?:top|bottom|left|right|color|width|style))?\s*:\s*([^;!]+)', re.I)
RADIUS = re.compile(r'(?:^|;)\s*border-radius\s*:\s*([^;!]+)', re.I)

def is_tint(val):
    v=val.strip().lower()
    if not v or v in ('transparent','none','inherit','initial','unset','currentcolor'): return False
    if 'rgba(0, 0, 0, 0)' in v or 'rgba(0,0,0,0)' in v: return False
    # pure white
    if re.fullmatch(r'#(fff|ffffff)', v): return False
    if re.fullmatch(r'rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)', v): return False
    # pure black alpha only
    if re.match(r'rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*(0|0\.0+)\s*\)', v): return False
    return True

def has_border(body):
    for m in BORDER.finditer(body):
        v=m.group(1).strip().lower()
        if v.startswith('0') or v.startswith('none') or v.startswith('none '): continue
        if 'transparent' in v: continue
        return True
    return False

hits=[]
for f in css_files:
    try: text=open(f,encoding='utf-8',errors='ignore').read()
    except: continue
    for ln_off, (sel, body) in enumerate(blocks(text)):
        bg = TINT.search(body)
        bd = has_border(body)
        rd = RADIUS.search(body)
        if bg and is_tint(bg.group(1)) and bd and rd:
            rv=rd.group(1).strip()
            if rv in ('0','0px','none'): continue
            hits.append((os.path.relpath(f,ROOT), sel[:160].replace('\n',' '), bg.group(1).strip()[:70], rv[:40]))

print("TOTAL matching rules:", len(hits))
from collections import Counter
c=Counter(h[0] for h in hits)
print("\nBY FILE:")
for f,n in c.most_common():
    print(f"  {n:4d}  {f}")
with open('scratch/audit_hits.json','w') as fp:
    json.dump(hits,fp,indent=1)
