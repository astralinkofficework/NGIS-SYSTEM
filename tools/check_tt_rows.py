with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'<tr[^>]*>[\s\S]*?</tr>', text))
for m in matches[:3]:
    print('Row snippet:\n', m.group(0)[:300])
