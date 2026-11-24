import os, re

for f in sorted(os.listdir('pages/student')):
    if f.endswith('.html'):
        p = os.path.join('pages/student', f)
        with open(p, 'r', encoding='utf-8') as fp:
            c = fp.read()
            if 'backdrop-blur' in c:
                print(f"=== {f} has backdrop-blur ===")
                for line in c.splitlines():
                    if 'backdrop-blur' in line:
                        print("  ", line.strip())
