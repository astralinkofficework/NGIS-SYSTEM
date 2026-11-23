import re

for path in ['pages/student/js/workspace.js', 'pages/student/css/workspace.css']:
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    print(f"=== {path} ===")
    for idx, line in enumerate(lines):
        if any(w in line.lower() for w in ['workspace-today-class-row', 'todayclasses', 'cls.active', 'active-class', 'workspace-status-dot']):
            print(f"  L{idx+1}: {line.strip()}")
