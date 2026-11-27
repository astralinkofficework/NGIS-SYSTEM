import os

for root, dirs, files in os.walk('assets/css'):
    for f in files:
        if f.endswith('.css'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                txt = fp.read()
            if 'mob-bn' in txt or 'bn-bar' in txt:
                print(f"Found in {p}")
