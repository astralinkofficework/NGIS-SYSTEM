import re, glob, os

css_files = glob.glob('assets/css/**/*.css', recursive=True) + glob.glob('pages/**/css/*.css', recursive=True)

print("=== SEARCHING SIDEBAR NAV STYLES IN CSS ===")
patterns = [
    r'\.nav-item',
    r'\.sidebar',
    r'\.nav-link',
    r'data-sidebar',
    r'sidebar-item'
]

results = {}
for f in css_files:
    with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
        content = fp.read()
    matches = []
    for pat in patterns:
        found = list(re.finditer(pat + r'[^{]*\{[^}]*\}', content))
        if found:
            matches.extend([m.group(0) for m in found])
    if matches:
        results[f] = len(matches)
        print(f"{f}: {len(matches)} rule blocks matching sidebar/nav-item")

print("\nTotal CSS files with sidebar rules:", len(results))
