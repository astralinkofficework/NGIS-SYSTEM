import os

paths = [
    'assets/js/hero.js',
    'pages/student/js/hero.js',
    'pages/teacher/js/hero.js',
]

for p in paths:
    if os.path.exists(p):
        print(f"=== {p} ({os.path.getsize(p)} bytes) ===")
        with open(p, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for l in lines[:40]:
                print(l.rstrip())
    else:
        print(f"=== {p} NOT FOUND ===")
