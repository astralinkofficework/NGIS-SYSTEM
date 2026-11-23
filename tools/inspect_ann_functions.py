with open('pages/shared/announcements.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'function\s+([a-zA-Z0-9_]+)\s*\(', text)
print("JavaScript functions in announcements.html:", set(matches))
