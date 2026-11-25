import os, re

for root, dirs, files in os.walk('pages/student'):
    for f in files:
        if f.endswith('.css'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                t = fh.read()
            if 'workspace-hero' in t:
                print(p)
