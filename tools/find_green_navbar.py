import os, re

for root, dirs, files in os.walk('.'):
    if 'node_modules' in root or '.git' in root:
        continue
    for f in files:
        if f.endswith('.css'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                text = fh.read()
            for i, line in enumerate(text.splitlines(), 1):
                if ('176B45' in line or '0F5132' in line or 'emerald' in line or 'green' in line) and ('navbar' in line or 'topbar' in line):
                    print(f'{p}:{i} -> {line.strip()[:140]}')
