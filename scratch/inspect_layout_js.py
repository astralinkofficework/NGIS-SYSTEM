with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Find major section comments and exported objects
comments = re.findall(r'/\*+[\s\S]*?\*+/', text[:15000])
for c in comments:
    lines = [l.strip() for l in c.split('\n') if l.strip()]
    if len(lines) > 1 and any(k in c.lower() for k in ['ngis', 'layout', 'sidebar', 'topbar', 'nav', 'spa', 'portal']):
        print("Section:", lines[0][:80])

# Find window. exports
window_exports = re.findall(r'window\.([a-zA-Z0-9_$]+)\s*=', text)
print("\nwindow exports:", set(window_exports))

# Check role configurations in layout.js
roles = re.findall(r'(?:role|portal)\s*===?\s*[\'"]([a-zA-Z0-9_-]+)[\'"]', text)
print("\nRoles referenced in layout.js:", set(roles))
