import os, re

for f in sorted(os.listdir('pages/student')):
    if f.endswith('.html'):
        p = os.path.join('pages/student', f)
        with open(p, 'r', encoding='utf-8') as fp:
            c = fp.read()
            matches = re.findall(r'<div[^>]*id="[^"]*[Mm]odal[^"]*"[^>]*>', c)
            matches += re.findall(r'<div[^>]*class="[^"]*(?:modal-overlay|dialog-backdrop|modal-backdrop)[^"]*"[^>]*>', c)
            if matches:
                print(f"=== {f} ({len(matches)} modals) ===")
                for m in set(matches):
                    print("  ", m[:120])
