import re

with open(r'c:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM\pages\student\student-assignments.html', 'r', encoding='utf-8') as f:
    text_ass = f.read()

tbody_match = re.search(r'<tbody class="divide-y divide-surface-borderLight">([\s\S]*?)</tbody>', text_ass)
if tbody_match:
    rows = re.findall(r'<tr class="hover:bg-surface-subtle[\s\S]*?</tr>', tbody_match.group(1))
    print(f'Total rows in table: {len(rows)}')
    for i, r in enumerate(rows):
        name = re.search(r'<div class="font-normal text-forest-800 text-\[12px\] truncate">([\s\S]*?)</div>', r)
        meta = re.search(r'<div class="text-\[10.5px\] text-ink-soft truncate">([\s\S]*?)</div>', r)
        icon = re.search(r'<div class="[^"]*flex items-center justify-center[^"]*"[\s\S]*?</div>', r)
        n = name.group(1) if name else ""
        m = meta.group(1) if meta else ""
        ic = icon.group(0).strip() if icon else ""
        print(f'Row {i+1}: {n} | {m}')
        print(f'   Icon: {ic}')
