import re

files = [
    'assets/css/design-system.css',
    'assets/css/app.css',
    'assets/css/navbar.css',
    'assets/css/interactions.css',
    'assets/css/ui-cleanup.css',
    'assets/css/shared-components.css'
]

for f in files:
    with open(f, 'r', encoding='utf-8') as fp:
        lines = fp.readlines()
    print(f"\n==================== {f} ====================")
    for i, line in enumerate(lines):
        if any(k in line for k in ['.nav-link', '.sidebar', '.side-nav']) and any(st in line for st in [':hover', ':active', ':focus', '.active', 'color', 'background', 'opacity', 'visibility']):
            # print snippet
            snippet = ''.join(lines[max(0, i-1):min(len(lines), i+8)])
            print(f"--- Line {i+1} ---")
            print(snippet[:300])
