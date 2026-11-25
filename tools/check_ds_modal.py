with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'lf-modal-overlay' in line:
        start = max(0, i - 15)
        end = min(len(lines), i + 35)
        print(f'=== Line {i+1} ===')
        print(''.join(lines[start:end]))
