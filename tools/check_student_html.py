with open('pages/student/student.html', 'r', encoding='utf-8') as f:
    text = f.read()

print('heroBanner:', 'heroBanner' in text)
print('class="hero":', 'class="hero"' in text or 'class="hero ' in text)
print('hero-body:', 'hero-body' in text)
