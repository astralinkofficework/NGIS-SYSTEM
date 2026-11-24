import os, re

for f in sorted(os.listdir('pages/student')):
    if f.endswith('.html'):
        p = os.path.join('pages/student', f)
        with open(p, 'r', encoding='utf-8') as fp:
            c = fp.read()
            css_links = re.findall(r'<link[^>]*href="([^"]+\.css)"[^>]*>', c)
            print(f"=== {f} ===")
            for l in css_links:
                print("  ", l)
