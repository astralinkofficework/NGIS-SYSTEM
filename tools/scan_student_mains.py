import glob
from bs4 import BeautifulSoup

for p in sorted(glob.glob('pages/student/*.html')):
    with open(p, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'html.parser')
    main = soup.find('main')
    if not main:
        continue
    children = [c for c in main.children if c.name]
    child_names = [f"{c.name}#{c.get('id')}.{c.get('class')}" for c in children]
    print(f"{p}:")
    for cn in child_names:
        print(f"   {cn}")
