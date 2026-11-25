with open('pages/shared/departments.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
print('All matches of Enrolled:')
for m in re.finditer(r'<[^>]*>[^<]*Enrolled[^<]*<[^>]*>', text):
    print(' ', m.group(0))

print('\nAll matches of Enter Hub:')
for m in re.finditer(r'<[^>]*>[^<]*Enter Hub[^<]*<[^>]*>', text):
    print(' ', m.group(0))
