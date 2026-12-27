"""Replace legacy UI font names with Plus Jakarta Sans in runtime CSS/HTML/JS sources."""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM")
LEGACY = re.compile(r'(?<=["\'])(Red Hat Text|Instrument Sans|Spline Sans Mono|Inter)(?=["\'])')
REPL = '"Plus Jakarta Sans"'  # only inside quoted strings, preserve original quote char

files = []
for d in ["assets/css", "assets/js", "pages"]:
    files.extend((ROOT / d).rglob("*.css"))
    files.extend((ROOT / d).rglob("*.js"))
    files.extend((ROOT / d).rglob("*.html"))
files.extend([ROOT / "index.html", ROOT / "404.html"])

changed = []
for p in sorted(set(files)):
    txt = p.read_text(encoding="utf-8")
    # Quote-preserving replacement inside quoted font names
    out = LEGACY.sub(lambda m: ('"' if m.group(0).startswith('"') else "'") + "Plus Jakarta Sans" + ('"' if m.group(0).endswith('"') else "'"), txt)
    # Legacy Google Fonts URL fragments (if any)
    out = out.replace("Red+Hat+Text", "Plus+Jakarta+Sans").replace("Instrument+Sans", "Plus+Jakarta+Sans").replace("Spline+Sans+Mono", "Plus+Jakarta+Sans")
    if out != txt:
        p.write_text(out, encoding="utf-8")
        changed.append(p.relative_to(ROOT).as_posix())

print(f"Swept legacy font names in {len(changed)} runtime files")
for c in changed[:20]:
    print(" ", c)
