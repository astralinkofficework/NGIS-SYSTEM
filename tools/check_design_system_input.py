with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'var(--color-surface, #FFFFFF)' in line and 'input' in line.lower():
        print(f'{i+1}: {line.strip()}')
        print(''.join(lines[max(0, i-5):min(len(lines), i+10)]))
        break
