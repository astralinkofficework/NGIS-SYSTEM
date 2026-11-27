import glob, os, re
from bs4 import BeautifulSoup

html_files = glob.glob('pages/**/*.html', recursive=True)

findings = []

for p in sorted(html_files):
    rel = p.replace('\\', '/')
    with open(p, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'html.parser')
    
    selects = soup.find_all('select')
    filter_elements = soup.find_all(lambda el: el.has_attr('class') and any(
        k in ' '.join(el['class']).lower() for k in [
            'toolbar', 'filter', 'sort', 'search-box', 'search-bar', 'search-wrap', 'table-actions', 'action-bar'
        ]
    ))
    
    if selects or filter_elements:
        findings.append({
            'page': rel,
            'select_count': len(selects),
            'select_ids': [s.get('id', '') for s in selects],
            'select_classes': [s.get('class', []) for s in selects],
            'filter_containers': [f"<{el.name} class='{' '.join(el.get('class', []))}'>" for el in filter_elements[:4]]
        })

print(f"Total matching pages: {len(findings)}")
for f in findings[:25]:
    print(f"\nPAGE: {f['page']}")
    print(f"  Selects ({f['select_count']}): {f['select_ids']}")
    print(f"  Containers: {f['filter_containers']}")
