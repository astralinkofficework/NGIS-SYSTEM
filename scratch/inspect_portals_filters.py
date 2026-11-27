from bs4 import BeautifulSoup
import glob, os

for pattern in ['pages/student/*.html', 'pages/teacher/*.html', 'pages/principal/*.html']:
    files = glob.glob(pattern)
    print(f"\n=== {pattern} ({len(files)} files) ===")
    for p in sorted(files):
        with open(p, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
        selects = soup.find_all('select')
        toolbars = soup.find_all(lambda el: el.has_attr('class') and any(k in ' '.join(el['class']).lower() for k in ['toolbar', 'filter', 'search-box', 'search-bar']))
        if selects or toolbars:
            ids = [s.get('id', '') for s in selects]
            print(f"  {os.path.basename(p)}: {len(selects)} selects ({ids}), {len(toolbars)} toolbars/filters")
