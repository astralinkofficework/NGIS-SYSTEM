import os
import re

for root, dirs, files in os.walk('assets'):
    for file in files:
        if file.endswith('.css') or file.endswith('.js'):
            p = os.path.join(root, file)
            with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            if 'sidebar-w-collapsed' in content:
                print(f"Found in {p}")
                for i, l in enumerate(content.splitlines()):
                    if 'sidebar-w-collapsed' in l:
                        print(f"  {i+1}: {l.strip()}")
