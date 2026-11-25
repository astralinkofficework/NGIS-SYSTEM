import os, re

for root, dirs, files in os.walk('assets'):
    for f in files:
        if f.endswith('.css'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                css = fh.read()
            for line in css.splitlines():
                if '.ngis-navbar' in line and ('background' in line or 'color' in line):
                    print(f'{p}: {line[:120]}')

for root, dirs, files in os.walk('pages/student'):
    for f in files:
        if f.endswith('.css'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                css = fh.read()
            for line in css.splitlines():
                if ('.ngis-navbar' in line or '.topbar' in line) and ('background' in line or 'color' in line):
                    print(f'{p}: {line[:120]}')
