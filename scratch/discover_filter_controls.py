import os, glob
from bs4 import BeautifulSoup
from collections import defaultdict

html_files = glob.glob('pages/**/*.html', recursive=True)
print(f'Total HTML files found: {len(html_files)}')

control_types = defaultdict(list)
all_select_classes = set()
all_dropdown_classes = set()
all_filter_classes = set()
all_toolbar_classes = set()

for path in html_files:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
            
        selects = soup.find_all('select')
        dropdowns = soup.find_all(lambda el: el.has_attr('class') and any('dropdown' in c.lower() for c in el['class']))
        filters = soup.find_all(lambda el: el.has_attr('class') and any('filter' in c.lower() for c in el['class']))
        toolbars = soup.find_all(lambda el: el.has_attr('class') and any('toolbar' in c.lower() for c in el['class']))
        sorts = soup.find_all(lambda el: el.has_attr('class') and any('sort' in c.lower() for c in el['class']))
        searches = soup.find_all('input', type='search') + soup.find_all('input', placeholder=lambda p: p and 'search' in p.lower())
        
        rel = os.path.relpath(path).replace('\\', '/')
        if selects:
            for s in selects:
                all_select_classes.update(s.get('class', []))
            control_types['selects'].append((rel, len(selects), [s.get('class', []) for s in selects[:3]]))
        if dropdowns:
            for d in dropdowns:
                all_dropdown_classes.update(d.get('class', []))
            control_types['dropdowns'].append((rel, len(dropdowns), [d.get('class', []) for d in dropdowns[:3]]))
        if filters:
            for fl in filters:
                all_filter_classes.update(fl.get('class', []))
            control_types['filters'].append((rel, len(filters), [fl.get('class', []) for fl in filters[:3]]))
        if toolbars:
            for t in toolbars:
                all_toolbar_classes.update(t.get('class', []))
            control_types['toolbars'].append((rel, len(toolbars), [t.get('class', []) for t in toolbars[:3]]))
        if sorts:
            control_types['sorts'].append((rel, len(sorts), [s.get('class', []) for s in sorts[:3]]))
        if searches:
            control_types['searches'].append((rel, len(searches)))
    except Exception as e:
        pass

print(f"Pages with <select>: {len(control_types['selects'])}")
print(f"Pages with dropdowns: {len(control_types['dropdowns'])}")
print(f"Pages with filters: {len(control_types['filters'])}")
print(f"Pages with toolbars: {len(control_types['toolbars'])}")
print(f"Pages with sorts: {len(control_types['sorts'])}")
print(f"Pages with searches: {len(control_types['searches'])}")

print('\nUnique Select Classes Sample (20):')
print(list(all_select_classes)[:20])

print('\nUnique Dropdown Classes Sample (20):')
print(list(all_dropdown_classes)[:20])

print('\nUnique Filter Classes Sample (20):')
print(list(all_filter_classes)[:20])

print('\nUnique Toolbar Classes Sample (20):')
print(list(all_toolbar_classes)[:20])
