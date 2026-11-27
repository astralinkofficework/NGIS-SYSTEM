import glob, os, re
from bs4 import BeautifulSoup

pages = [
    'pages/student/student-grades.html',
    'pages/student/student-exams.html',
    'pages/student/student-attendance.html',
    'pages/student/student-schedule.html',
    'pages/teacher/teacher-attendance.html',
    'pages/teacher/teacher-classes.html',
    'pages/admin/admin.html',
    'pages/principal/principal.html'
]

for p in pages:
    if not os.path.exists(p):
        continue
    print(f"\n==================== {p} ====================")
    with open(p, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'html.parser')
        
    # Find any select, input[search], button with dropdown/filter
    controls = soup.find_all(['select', 'input'])
    for c in controls:
        if c.name == 'select':
            print(f"SELECT: id={c.get('id')} class={c.get('class')} options={len(c.find_all('option'))}")
            # print parent
            parent = c.parent
            print(f"  Parent: <{parent.name} class='{parent.get('class')}'>")
        elif c.name == 'input' and (c.get('type') in ['search', 'text', 'date'] or 'search' in str(c.get('placeholder', '')).lower()):
            if 'search' in str(c.get('id', '')).lower() or 'search' in str(c.get('placeholder', '')).lower() or 'filter' in str(c.get('id', '')).lower() or c.get('type') == 'date':
                print(f"INPUT [{c.get('type')}]: id={c.get('id')} class={c.get('class')} placeholder='{c.get('placeholder')}'")
                print(f"  Parent: <{c.parent.name} class='{c.parent.get('class')}'>")
                
    # Also find any custom dropdown triggers / filter buttons
    custom_dd = soup.find_all(lambda el: el.has_attr('class') and any(k in ' '.join(el['class']).lower() for k in ['filter-btn', 'filter-chip', 'dropdown', 'select-btn', 'toolbar-select', 'btn-filter']))
    for d in custom_dd[:5]:
        print(f"CUSTOM DD/FILTER: <{d.name} class='{d.get('class')}'> text='{d.get_text(strip=True)[:40]}'")
