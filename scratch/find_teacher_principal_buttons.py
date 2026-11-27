import os
import re

for folder in ['pages/teacher', 'pages/principal']:
    for f in os.listdir(folder):
        if f.endswith('.html'):
            p = os.path.join(folder, f)
            with open(p, 'r', encoding='utf-8') as fh:
                t = fh.read()
            m = re.findall(r'<button\b[^>]*class=["\']([^"\']*\bbtn\b[^"\']*)["\'][^>]*>(.*?)</button>', t, re.DOTALL)
            if m:
                print(f"{p} ({len(m)} buttons):")
                for cls, inner in m[:3]:
                    c = re.sub(r'<[^>]+>', '', inner).strip().replace('\n', ' ')[:30]
                    print(f"  {c} -> {cls}")
