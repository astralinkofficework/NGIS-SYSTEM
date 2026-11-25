with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '.ngis-nav-brand-wrap {' in line:
        print(''.join(lines[max(0, i-10):min(len(lines), i+40)]))
        break
