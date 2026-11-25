with open('assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'var(--input-bg)' in line:
        print(f'{i+1}: {line.strip()}')
        print(''.join(lines[max(0, i-5):min(len(lines), i+10)]))
        break
