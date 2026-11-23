with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
    text = f.read()

lines = text.splitlines()
start = 0
for i, line in enumerate(lines):
    if 'placeholder.outerHTML = html;' in line:
        start = max(0, i - 150)
        end = min(len(lines), i + 20)
        for j in range(start, end):
            print(f"{j+1}: {lines[j]}")
        break
