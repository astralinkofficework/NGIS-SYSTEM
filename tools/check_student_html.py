with open('pages/student/student.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
print('Search IDs in student.html:', re.findall(r'id=["\'][^"\']*search[^"\']*["\']', text, re.I))
print('Has navbar.js:', 'navbar.js' in text)
print('Has layout.js:', 'layout.js' in text)

# Print any header or topbar HTML in student.html
for line in text.split('\n')[:80]:
    if 'header' in line or 'nav' in line or 'search' in line or '<script' in line:
        print(line.strip())
