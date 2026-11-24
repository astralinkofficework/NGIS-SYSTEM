import re

with open('pages/student/student-profile.html', 'r', encoding='utf-8') as f:
    html = f.read()

print('File length:', len(html))
print('Hero headers:')
for m in re.findall(r'<header[^>]*>.*?</header>', html, re.DOTALL):
    print(m[:300])

print('\nPanes:')
for m in re.findall(r'id="[^"]*Pane[^"]*"', html):
    print(m)

print('\nTabs:')
for m in re.findall(r'id="[^"]*Tab[^"]*"', html):
    print(m)

print('\nAvatar refs:')
for m in re.findall(r'id="[^"]*Avatar[^"]*"', html):
    print(m)

print('\nModals:')
for m in re.findall(r'id="[^"]*Modal[^"]*"', html):
    print(m)
