with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.splitlines(), 1):
    if 'showHeroBody' in line or 'hero-subpage-strip' in line:
        print(f'{i}: {line}')
