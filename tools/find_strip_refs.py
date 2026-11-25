import os

for root, dirs, files in os.walk('.'):
    if 'node_modules' in root or '.git' in root:
        continue
    for f in files:
        if f.endswith(('.css', '.js', '.html')):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                t = fh.read()
            if 'hero-subpage-strip' in t or 'hero-strip' in t:
                print(p)
