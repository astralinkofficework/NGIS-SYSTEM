"""Remove ONLY decorative icons next to main page titles (Part 5 / step 12-13)."""
import re
from pathlib import Path

changed=[]
def edit(p, fn):
    t=p.read_text(encoding='utf-8'); n=fn(t)
    if n!=t:
        p.write_text(n,encoding='utf-8'); changed.append(str(p).replace('\\','/'))

def h1_icons(t):
    # Standardized Page Header: first child of <h1> is a decorative icon span.
    def fix(m):
        head, body = m.group(1), m.group(2)
        body2, n = re.subn(r'^\s*<span\b[^>]*data-ngis-icon="[^"]+"[^>]*>\s*</span>\s*', '', body, count=1, flags=re.I)
        if not n:
            body2, n = re.subn(r'^\s*<span\b[^>]*data-ngis-icon="[^"]+"[^>]*>\s*[^<]*\s*</span>\s*', '', body, count=1, flags=re.I)
        if not n: return m.group(0)
        # Drop the flex/gap utilities that existed purely to lay out the icon.
        head = head.replace(' flex items-center gap-2.5','')
        head = re.sub(r'\s*style="([^"]*)"', lambda sm: ' style="'+re.sub(r'display:flex;|align-items:center;|gap:10px;','',sm.group(1))+'"' if re.search(r'display:flex;|align-items:center;|gap:10px;',sm.group(1)) else sm.group(0), head)
        return '<h1'+head+'>'+body2+'</h1>'
    return re.sub(r'<h1([^>]*)>(.*?)</h1>', fix, t, flags=re.I|re.S)

def known(t):
    # Dedicated page-title icon wrappers (static markup).
    t=re.sub(r'\s*<div class="ngis-page-banner-icon"[^>]*>\s*<span[^>]*></span>\s*</div>', '', t)
    t=re.sub(r'\s*<span class="(?:tp-title-icon|sa-title-icon|nb-title-icon)"[^>]*aria-hidden="true"[^>]*>\s*</span>', '', t)
    t=re.sub(r'\s*<span class="sr-page-icon"[^>]*>\s*<span[^>]*>\s*</span>\s*</span>', '', t)
    return t

for p in sorted(Path('pages').glob('**/*.html')):
    edit(p, lambda t: known(h1_icons(t)))
print('changed',len(changed))
for c in changed: print(' ',c)
