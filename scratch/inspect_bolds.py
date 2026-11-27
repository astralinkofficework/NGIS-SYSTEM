import re

files = [
    'assets/css/shared-components.css',
    'assets/css/app.css',
    'assets/css/interactions.css',
]

for p in files:
    print(f"=== {p} ===")
    with open(p, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    for i, l in enumerate(lines):
        if re.search(r'(?:font-weight\s*:\s*(?:700|800|900|bold|bolder)|font-bold|font-extrabold)', l):
            print(f"  Line {i+1}: {l.strip()}")
