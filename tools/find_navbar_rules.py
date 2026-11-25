import re

files = ['assets/css/design-system.css', 'assets/css/navbar.css', 'assets/css/shared-components.css', 'assets/css/ui-cleanup.css']
for fpath in files:
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    matches = re.findall(r'[^{}]*?ngis-navbar[^{}]*?\{[^{}]*?\}', content, re.DOTALL)
    print(f"=== {fpath} ({len(matches)} rules) ===")
    for m in matches:
        if '#176B45' in m or '#176b45' in m or 'background' in m:
            print(m.strip()[:200])
            print("---")
