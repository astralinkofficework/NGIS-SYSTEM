import os, glob, sqlite3, json, re

print('=== 1. FILES WITH ATTENDANCE IN FILENAME ===')
attendance_files = []
for root, dirs, files in os.walk('.'):
    if any(p in root for p in ['.git', 'node_modules', '.agents', '.gemini', 'brain', '__pycache__', 'NGIS-audit-evidence']):
        continue
    for f in files:
        if 'attendance' in f.lower() or 'absence' in f.lower():
            p = os.path.join(root, f)
            attendance_files.append(p)
            print(p)

print(f'\nTotal attendance-named files: {len(attendance_files)}')

print('\n=== 2. SQLITE DATABASES AUDIT ===')
for db in ['academic.db', 'academic_store.db']:
    if os.path.exists(db):
        print(f'Checking {db}:')
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        cursor.execute("SELECT name, type, sql FROM sqlite_master WHERE type IN ('table', 'view')")
        for name, typ, sql in cursor.fetchall():
            if 'attendance' in name.lower() or (sql and 'attendance' in sql.lower()):
                print(f'  {typ}: {name}')
                if typ == 'table':
                    cursor.execute(f'PRAGMA table_info({name})')
                    cols = [c[1] for c in cursor.fetchall()]
                    print(f'    Columns: {cols}')
                    cursor.execute(f'SELECT count(*) FROM {name}')
                    print(f'    Row count: {cursor.fetchone()[0]}')
        conn.close()

print('\n=== 3. PYTHON BACKEND FILES WITH ATTENDANCE REFERENCES ===')
py_refs = {}
for pyf in sorted(glob.glob('*.py') + glob.glob('tools/*.py')):
    try:
        content = open(pyf, encoding='utf-8').read()
        matches = re.findall(r'.{0,40}attendance.{0,40}', content, re.I)
        if matches:
            py_refs[pyf] = len(matches)
            print(f'{pyf} ({len(matches)} matches):')
            for m in matches[:4]:
                print(f'    {m.strip()}')
    except Exception as e:
        pass

print('\n=== 4. SERVER.PY ROUTES AUDIT ===')
if os.path.exists('server.py'):
    with open('server.py', encoding='utf-8') as f:
        s_text = f.read()
    s_matches = re.findall(r'(\/api\/[a-zA-Z0-9_\-\/]+attendance[a-zA-Z0-9_\-\/]*)', s_text, re.I)
    print('Attendance API endpoints found in server.py:', set(s_matches))
    for m in re.finditer(r'(def\s+[a-zA-Z0-9_]*attendance[a-zA-Z0-9_]*.*?):', s_text, re.I):
        print('  Handler:', m.group(1))

print('\n=== 5. HTML FILES AUDIT (PORTAL-BY-PORTAL) ===')
html_refs = {}
for root, dirs, files in os.walk('pages'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            try:
                content = open(p, encoding='utf-8').read()
                matches = re.findall(r'.{0,30}attendance.{0,30}', content, re.I)
                if matches:
                    html_refs[p] = len(matches)
            except:
                pass

print(f'Total HTML pages referencing attendance: {len(html_refs)}')
for p, count in sorted(html_refs.items()):
    print(f'  {p} ({count} occurrences)')

print('\n=== 6. JS AND CSS AUDIT ===')
js_css_refs = {}
for root, dirs, files in os.walk('assets'):
    for f in files:
        if f.endswith(('.js', '.css')):
            p = os.path.join(root, f)
            try:
                content = open(p, encoding='utf-8').read()
                matches = re.findall(r'.{0,30}attendance.{0,30}', content, re.I)
                if matches:
                    js_css_refs[p] = len(matches)
            except:
                pass

for p, count in sorted(js_css_refs.items()):
    print(f'  {p} ({count} occurrences)')
