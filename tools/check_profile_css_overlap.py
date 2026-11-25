with open('pages/student/css/profile-v2.css', 'r', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines(), 1):
    if any(k in line.lower() for k in ['overlap', 'margin-top', 'herobanner', 'subpage-container', 'readonly']):
        print(f'{i}: {line}')
