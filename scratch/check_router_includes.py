import os
import re

html_files = []
for root, dirs, files in os.walk('.'):
    if any(x in root for x in ['node_modules', '.git', '.gemini', '.vscode']):
        continue
    for f in files:
        if f.endswith('.html') or f.endswith('.js'):
            html_files.append(os.path.join(root, f))

router_includers = []
for p in html_files:
    try:
        with open(p, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        if 'ngis-router.js' in content:
            router_includers.append(p)
    except Exception:
        pass

print(f"Files referencing 'ngis-router.js': {len(router_includers)}")
for p in router_includers[:20]:
    print("  ", p)
