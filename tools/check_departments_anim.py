with open(r'pages/shared/departments.html', 'r', encoding='utf-8') as f:
    c = f.read()

import re

# Find <style> blocks
styles = re.findall(r'<style[\s\S]*?</style>', c)
print(f"Found {len(styles)} <style> blocks:")
for s in styles:
    print(s[:500])
    print("="*40)

# Search for any animation or transform or moving keywords
keywords = ['keyframes', 'animation', 'animate', 'transform', 'translate', 'transition', 'hover:-translate', 'scale']
for kw in keywords:
    matches = re.findall(rf'[^;{{\n\r]*{kw}[^;}}\n\r]*', c, re.IGNORECASE)
    print(f"Keyword '{kw}': {len(matches)} occurrences")
    for m in matches[:5]:
        print("  ", m.strip())
