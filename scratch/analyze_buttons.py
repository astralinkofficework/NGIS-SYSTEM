import os
import re

css_files = []
for root, dirs, files in os.walk('.'):
    if 'node_modules' in root or '.git' in root or '.gemini' in root or '.vscode' in root:
        continue
    for f in files:
        if f.endswith('.css'):
            css_files.append(os.path.join(root, f))

print(f"Total CSS files found: {len(css_files)}")

btn_patterns = [
    r'\.btn\b[^{]*\{[^}]*\}',
    r'\.btn-[a-zA-Z0-9_-]+[^{]*\{[^}]*\}',
    r'\.ngis-btn[^{]*\{[^}]*\}',
    r'\.ngis-btn-[a-zA-Z0-9_-]+[^{]*\{[^}]*\}',
    r'button[^{]*\{[^}]*\}',
]

findings = {}
for path in css_files:
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            # find all button selectors
            matches = re.findall(r'(\.[a-zA-Z0-9_-]*btn[a-zA-Z0-9_-]*)\s*\{([^}]+)\}', content, re.IGNORECASE)
            if matches:
                findings[path] = matches
    except Exception as e:
        pass

print(f"CSS files with button styles: {len(findings)}")
for p, m in findings.items():
    print(f"\n=== {p} ({len(m)} button rules) ===")
    for sel, body in m[:10]:
        # print concise summary
        bg = re.search(r'background(?:-color)?\s*:\s*([^;]+);', body)
        border = re.search(r'border(?:-[a-z]+)?\s*:\s*([^;]+);', body)
        color = re.search(r'(?<!background-)color\s*:\s*([^;]+);', body)
        print(f"  {sel}: bg={bg.group(1).strip() if bg else 'none'} | border={border.group(1).strip() if border else 'none'} | color={color.group(1).strip() if color else 'none'}")
