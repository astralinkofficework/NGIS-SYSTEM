import re, json
from pathlib import Path
rows=[]
for p in sorted(Path('pages').glob('**/*.html')):
    lines=p.read_text(encoding='utf-8',errors='replace').splitlines()
    for i,l in enumerate(lines):
        if re.search(r'<h1\b',l,re.I):
            ctx='\n'.join(lines[max(0,i-6):i+4])
            icons=re.findall(r'(?:class="([^"]*(?:icon|ico|glyph)[^"]*)"|data-ngis-icon="([^"]+)"|<svg\b|<i\b[^>]*class="([^"]+)")',ctx,re.I)
            rows.append({'page':str(p).replace('\\','/'),'line':i+1,'h1':l.strip()[:150],
                         'icons':[a or b or c for a,b,c in icons], 'context':ctx[:600]})
Path('scratch/audit_title_icons.json').write_text(json.dumps(rows,indent=1),encoding='utf-8')
for r in rows:
    if r['icons']:
        print(f"{r['page']}:{r['line']}  {r['icons']}")
print('total h1',len(rows),'with nearby icon',sum(1 for r in rows if r['icons']))
