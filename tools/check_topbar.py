import os, re

files = [
    'pages/student/student-profile.html',
    'pages/student/student.html',
    'pages/student/student-calendar.html',
    'pages/student/student-notifications.html',
    'pages/student/student-assignments.html',
    'pages/student/student-timetable.html'
]

for fp in files:
    if os.path.exists(fp):
        with open(fp, 'r', encoding='utf-8') as f:
            html = f.read()
        print(f'=== {fp} ===')
        # Check where New Gateway International School appears
        for i, line in enumerate(html.splitlines(), 1):
            if 'New Gateway' in line or 'brand' in line.lower() or 'topbar' in line.lower():
                if any(k in line.lower() for k in ['header', 'topbar', 'nav', 'logo', 'portal-header']):
                    print(f'  L{i}: {line.strip()[:140]}')
