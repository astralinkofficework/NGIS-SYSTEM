import os
import re

portal_dirs = [
    'pages/student/css',
    'pages/teacher/css',
    'pages/principal/css',
    'pages/admin/css'
]

findings = []
for d in portal_dirs:
    if not os.path.exists(d):
        continue
    for f in os.listdir(d):
        if f.endswith('.css'):
            p = os.path.join(d, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fh:
                text = fh.read()
            # find button selectors with background white or transparent and border
            matches = re.finditer(r'([^{}]*(?:btn|button)[^{}]*)\{([^}]+)\}', text, re.IGNORECASE)
            for m in matches:
                sel = m.group(1).strip()
                if any(x in sel for x in [':hover', ':active', ':focus', '@', ':disabled']):
                    continue
                body = m.group(2).strip()
                bg_m = re.search(r'background(?:-color)?\s*:\s*([^;]+);', body)
                border_m = re.search(r'border(?:-[a-z]+)?\s*:\s*([^;]+);', body)
                if bg_m and border_m:
                    bg = bg_m.group(1).strip().lower()
                    br = border_m.group(1).strip().lower()
                    if ('#fff' in bg or 'white' in bg or 'transparent' in bg) and 'none' not in br and 'transparent' not in br:
                        findings.append((p, sel, bg, br))

print(f"Total potential outline/white buttons in portal CSS: {len(findings)}")
for p, s, bg, br in findings[:30]:
    print(f"{p} -> {s} [bg: {bg}, border: {br}]")
