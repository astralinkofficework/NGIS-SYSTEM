import os

for root, dirs, files in os.walk('assets'):
    for f in files:
        if f.endswith('.js') or f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                txt = fp.read()
            if 'ngis-router' in txt:
                print(f"Found in {p}")
