with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'function\s+([a-zA-Z0-9_]+)\s*\(', text)
print("Function definitions in layout.js:", matches[:30])

# Where is sidebar appended?
for i, l in enumerate(text.splitlines()):
    if 'document.body.appendChild' in l or 'shell.appendChild' in l or 'insertBefore' in l:
        print(f"Line {i+1}: {l.strip()}")
