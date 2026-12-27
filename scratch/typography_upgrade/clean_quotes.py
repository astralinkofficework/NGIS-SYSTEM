"""Clean nested/doubled quotes introduced around Plus Jakarta Sans."""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM")
files = []
for d in ["assets/css", "assets/js", "pages"]:
    files += list((ROOT / d).rglob("*.css"))
    files += list((ROOT / d).rglob("*.js"))
    files += list((ROOT / d).rglob("*.html"))
files.append(ROOT / "scratch/classwork-portal-zip/classwork-zip.base.css")

SINGLE = "'Plus Jakarta Sans'"
DOUBLE = '"Plus Jakarta Sans"'
n = 0
for p in sorted(set(files)):
    s = p.read_text(encoding="utf-8")
    o = s
    o = o.replace('"' + SINGLE + '"', SINGLE)
    o = re.sub(r"'{1,3}\s*Plus Jakarta Sans\s*'{1,3}", SINGLE, o)
    o = re.sub(r'"{1,3}\s*Plus Jakarta Sans\s*"{1,3}', DOUBLE, o)
    o = re.sub(r"('Plus Jakarta Sans'|\"Plus Jakarta Sans\"),\s*\1\b", r"\1", o)
    o = o.replace("Plus Jakarta Sans / Plus Jakarta Sans / Plus Jakarta Sans", "Plus Jakarta Sans")
    o = o.replace("Plus Jakarta Sans / Plus Jakarta Sans", "Plus Jakarta Sans")
    if o != s:
        p.write_text(o, encoding="utf-8")
        n += 1
print("Cleaned nested quotes in", n, "files")
