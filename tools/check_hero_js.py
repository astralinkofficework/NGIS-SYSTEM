with open('pages/student/js/hero.js', 'r', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines()):
    if 'showHeroBody' in line or 'hero-strip' in line or 'hero-subpage' in line:
        print(f'L{i+1}: {line}')
