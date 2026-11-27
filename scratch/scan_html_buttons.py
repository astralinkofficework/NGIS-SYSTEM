import os
import re
from collections import Counter

html_files = []
for root, dirs, files in os.walk('.'):
    if any(x in root for x in ['node_modules', '.git', '.gemini', '.vscode']):
        continue
    for f in files:
        if f.endswith('.html'):
            html_files.append(os.path.join(root, f))

button_classes = Counter()
button_tags = 0
a_btn_count = 0
button_types = Counter()

for p in html_files:
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    btns = re.findall(r'<button\b([^>]*)>', content, re.IGNORECASE)
    button_tags += len(btns)
    for b in btns:
        cls_match = re.search(r'class=["\']([^"\']+)["\']', b)
        if cls_match:
            classes = cls_match.group(1).split()
            for c in classes:
                button_classes[c] += 1
    a_btns = re.findall(r'<a\b[^>]*class=["\']([^"\']*\bbtn\b[^"\']*)["\']', content, re.IGNORECASE)
    a_btn_count += len(a_btns)

print(f"Total HTML pages: {len(html_files)}")
print(f"Total <button> elements: {button_tags}")
print(f"Total <a class=\"btn...\"> elements: {a_btn_count}")
print("\nMost common button classes:")
for c, cnt in button_classes.most_common(50):
    if any(k in c.lower() for k in ['btn', 'action', 'control', 'filter', 'tab', 'close', 'more', 'nav', 'page']):
        print(f"  {c}: {cnt}")
