import re

with open('pages/shared/announcements.html', 'r', encoding='utf-8') as f:
    text = f.read()

print('File length:', len(text))
# Find main containers
for m in re.finditer(r'<div[^>]*class="([^"]*)"', text):
    cls = m.group(1)
    if 'ann-' in cls or 'subpage' in cls or 'container' in cls or 'grid' in cls or 'max-w' in cls:
        print(cls[:80])
