import os
import re

css_files = []
for folder in ['assets', 'pages']:
    for root, dirs, files in os.walk(folder):
        for f in files:
            if f.endswith('.css'):
                css_files.append(os.path.join(root, f))

overlay_rules = []
outline_buttons = []

for p in css_files:
    try:
        with open(p, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
    except Exception:
        continue

    # find hover overlay rules on buttons
    matches = re.finditer(r'([^{}]*(?:btn|button)[^{}]*:hover[^{}]*)\{([^}]+)\}', text, re.IGNORECASE)
    for m in matches:
        sel = m.group(1).strip()
        body = m.group(2).strip()
        if any(k in body.lower() for k in ['rgba', 'background:', 'background-color:', '::before', '::after', 'content:']):
            overlay_rules.append((p, sel, body))

    # find resting outline buttons
    matches2 = re.finditer(r'([^{}]*(?:btn|button)[^{}]*)\{([^}]+)\}', text, re.IGNORECASE)
    for m in matches2:
        sel = m.group(1).strip()
        if ':hover' in sel or ':active' in sel or ':focus' in sel or '@' in sel or ':disabled' in sel:
            continue
        body = m.group(2).strip()
        bg_m = re.search(r'background(?:-color)?\s*:\s*([^;]+);', body)
        border_m = re.search(r'border(?:-[a-z]+)?\s*:\s*([^;]+);', body)
        if bg_m and border_m:
            bg_val = bg_m.group(1).strip().lower()
            border_val = border_m.group(1).strip().lower()
            if ('transparent' in bg_val or '#fff' in bg_val or 'white' in bg_val) and 'none' not in border_val and 'transparent' not in border_val:
                outline_buttons.append((p, sel, bg_val, border_val))

print(f"Scanned {len(css_files)} project CSS files.")
print(f"Discovered {len(overlay_rules)} button hover overlay / background-shift rules.")
print(f"Discovered {len(outline_buttons)} resting outline/white-on-card button rules.")

print("\n--- Button Hover Overlay Rules (first 25) ---")
for p, s, b in overlay_rules[:25]:
    print(f"{p} -> {s}: {b.replace(chr(10), ' ')[:100]}")

print("\n--- Outline/White Button Rules (first 25) ---")
for p, s, bg, br in outline_buttons[:25]:
    print(f"{p} -> {s}: bg={bg} | border={br}")
