import os
import re

search_inputs = []
for root, dirs, files in os.walk('pages'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            c = open(p, encoding='utf-8', errors='ignore').read()
            matches = re.findall(r'<input[^>]+(?:type=["\']search["\']|placeholder=["\'][^"\']*search[^"\']*["\']|id=["\'][^"\']*search[^"\']*["\'])[^>]*>', c, re.IGNORECASE)
            if matches:
                search_inputs.append((p, len(matches), matches))

# Also check root index.html if any
for f in ['index.html']:
    if os.path.exists(f):
        c = open(f, encoding='utf-8', errors='ignore').read()
        matches = re.findall(r'<input[^>]+(?:type=["\']search["\']|placeholder=["\'][^"\']*search[^"\']*["\']|id=["\'][^"\']*search[^"\']*["\'])[^>]*>', c, re.IGNORECASE)
        if matches:
            search_inputs.append((f, len(matches), matches))

print(f"Total HTML pages with search inputs: {len(search_inputs)}")
for p, count, matches in sorted(search_inputs):
    print(f"{p:55} ({count})")
    for m in matches:
        print("   ", m.strip()[:110])
