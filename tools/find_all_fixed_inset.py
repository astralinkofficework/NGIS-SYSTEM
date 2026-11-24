import os, re

for f in sorted(os.listdir('pages/student')):
    if f.endswith('.html'):
        p = os.path.join('pages/student', f)
        with open(p, 'r', encoding='utf-8') as fp:
            c = fp.read()
            # check for backdrop, modal, fixed inset-0
            matches = re.findall(r'<div[^>]*fixed\s+inset-0[^>]*>', c)
            if matches:
                print(f"=== {f} fixed inset-0 ===")
                for m in set(matches):
                    print("  ", m[:140])
