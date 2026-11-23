with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'(\.wktt-[^{]*\{[^}]*\})', text)
print(f"Total wktt rules: {len(matches)}")
for m in matches:
    if 'head' in m or 'day' in m or 'row' in m or 'body' in m:
        print(m.strip())
        print('---')
