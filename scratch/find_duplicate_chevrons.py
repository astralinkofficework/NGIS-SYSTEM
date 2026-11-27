import glob, os
from bs4 import BeautifulSoup

html_files = glob.glob('pages/**/*.html', recursive=True)

duplicate_chevron_pages = []

for p in html_files:
    rel = p.replace('\\', '/')
    with open(p, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'html.parser')
    
    selects = soup.find_all('select')
    for s in selects:
        parent = s.parent
        if parent:
            # check siblings
            chevrons = parent.find_all(lambda el: el != s and (
                ('expand_more' in el.get_text() or 'chevron' in ' '.join(el.get('class', [])).lower() or el.get('data-ngis-icon') in ['chevronDown', 'expand'])
            ))
            if chevrons:
                duplicate_chevron_pages.append({
                    'page': rel,
                    'select_id': s.get('id', ''),
                    'select_class': s.get('class', []),
                    'chevron_tag': [f"<{c.name} class='{c.get('class')}'>{c.get_text(strip=True)}</{c.name}>" for c in chevrons]
                })

print(f"Total duplicate chevron patterns found: {len(duplicate_chevron_pages)}")
for d in duplicate_chevron_pages[:15]:
    print(f"  {d['page']} -> #{d['select_id']} with {d['chevron_tag']}")
