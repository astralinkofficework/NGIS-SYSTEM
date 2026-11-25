with open('assets/js/navbar.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'ngis-navbar' in line or 'ngisGlobalNavbar' in line:
        start = max(0, i - 20)
        end = min(len(lines), i + 80)
        print(''.join(lines[start:end]))
        break
