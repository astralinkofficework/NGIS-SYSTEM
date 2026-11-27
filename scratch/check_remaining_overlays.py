import os
import re

css_files = []
for folder in ['assets', 'pages']:
    for root, dirs, files in os.walk(folder):
        for f in files:
            if f.endswith('.css'):
                css_files.append(os.path.join(root, f))

remaining_overlays = []
for p in css_files:
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()
    # Check for button hover overlays with rgba or pseudo-elements
    matches = re.finditer(r'([^{}]*(?:btn|button)[^{}]*:hover[^{}]*)\{([^}]+)\}', text, re.IGNORECASE)
    for m in matches:
        sel = m.group(1).strip()
        body = m.group(2).strip()
        if 'rgba(' in body and ('background' in body or 'border' in body):
            remaining_overlays.append((p, sel, body))

print(f"Remaining button hover rgba overlay rules: {len(remaining_overlays)}")
for p, s, b in remaining_overlays:
    print(f"  {p} -> {s}: {b.replace(chr(10), ' ')}")
