import os
import re

css_files = [
    'assets/css/design-system.css',
    'assets/css/shared-components.css',
    'assets/css/app.css',
    'assets/css/interactions.css',
    'assets/css/hero.css',
    'assets/css/navbar.css',
]

for p in css_files:
    if not os.path.exists(p):
        continue
    with open(p, 'r', encoding='utf-8') as f:
        text = f.read()
    
    # check bold font weights
    bolds = re.findall(r'(?:font-weight\s*:\s*(?:700|800|900|bold|bolder)|font-bold|font-extrabold)', text)
    print(f"{p}: found {len(bolds)} bold occurrences")
    
    # check outline buttons that might be unstyled
    unfilled = re.findall(r'(\.(?:btn|ngis-btn|btn-outline)[^{]*{\s*background:\s*transparent[^}]*})', text)
    if unfilled:
        print(f"  {p}: {len(unfilled)} transparent button rules")
