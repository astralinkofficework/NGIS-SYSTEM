import os, re

for f in os.listdir('pages/student'):
    if f.endswith('.html'):
        p = os.path.join('pages/student', f)
        with open(p, 'r', encoding='utf-8') as fh:
            t = fh.read()
        classes = set(re.findall(r'class=[\'"]([^\'"]*(?:modal|overlay|backdrop|dialog)[^\'"]*)[\'"]', t))
        if classes:
            print(f'=== {f} ===')
            for c in sorted(classes):
                for part in c.split():
                    if any(k in part.lower() for k in ['modal', 'backdrop', 'overlay', 'dialog']):
                        print('  ', part)
