import re

with open('pages/shared/departments.html', 'r', encoding='utf-8') as f:
    c = f.read()

matches = re.findall(r'group-hover:[^\s\"\'<>]+', c)
print('group-hover classes:', set(matches))

# Check for any translation or transform utilities
trans_matches = re.findall(r'translate[^\s\"\'<>]+', c)
print('translate classes:', set(trans_matches))

# Check card footer
lines = c.splitlines()
for idx, line in enumerate(lines):
    if 'Open Department Hub' in line or 'dept-card' in line or 'chevron' in line:
        print(f"{idx+1}: {line.strip()[:100]}")
