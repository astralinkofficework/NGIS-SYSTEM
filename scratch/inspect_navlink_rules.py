import re

files = [
    'assets/css/design-system.css',
    'assets/css/app.css',
    'assets/css/shared-components.css',
    'assets/css/ui-cleanup.css',
    'assets/css/interactions.css'
]

for f in files:
    with open(f, 'r', encoding='utf-8') as fp:
        c = fp.read()
    print(f"\n==================== {f} ====================")
    matches = re.findall(r'([^{}\n]*\.nav-link[^{]*\{[^}]*\})', c)
    for m in matches:
        if any(w in m for w in ['color', 'background', 'hover', 'active', 'focus', 'opacity', 'visibility']):
            print(m.strip()[:180])
            print('-'*20)
