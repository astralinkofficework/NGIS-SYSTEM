import os

for root, dirs, files in os.walk('pages'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                t = fh.read()
            if 'hero-body' in t and ('student' in p or 'teacher' in p):
                print(p)
