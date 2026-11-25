with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re

# Replace :has(PARENT:has(CHILD)) with :has(PARENT CHILD)
# Examples:
# :has(#heroBanner:has(.hero-body)) -> :has(#heroBanner .hero-body)
# :has(.hero-main:has(.hero-body)) -> :has(.hero-main .hero-body)
# :has(.hero:has(.hero-body)) -> :has(.hero .hero-body)
# :has(#heroBanner:has(.hero-strip)) -> :has(#heroBanner .hero-strip)
# :has(.hero:has(.hero-strip)) -> :has(.hero .hero-strip)

def fix_nested_has(match):
    parent = match.group(1)
    child = match.group(2)
    return f":has({parent} {child})"

pattern = r':has\(([^:()]+):has\(([^()]+)\)\)'

new_text, count = re.subn(pattern, fix_nested_has, text)
print(f"Fixed {count} occurrences of nested :has()!")

with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
    f.write(new_text)

print("Saved assets/css/navbar.css successfully!")
