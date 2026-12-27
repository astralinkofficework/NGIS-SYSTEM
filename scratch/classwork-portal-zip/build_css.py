import re
from pathlib import Path

ROOT = Path(r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM")
BASE = ROOT / "scratch/classwork-portal-zip/classwork-zip.base.css"
OUT = ROOT / "assets/css/classwork-zip.css"

SHIELD = ":not(#__cw_a__):not(#__cw_b__):not(#__cw_c__):not(#__cw_d__):not(#__cw_e__):not(#__cw_f__)"
raw = BASE.read_text(encoding="utf-8")
src = re.sub(r"/\*[\s\S]*?\*/", "", raw)


def split_top(sel):
    """Split selector list on commas outside parentheses/quotes."""
    parts, buf, depth, quote = [], [], 0, None
    for ch in sel:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def transform(sel):
    if sel.lstrip().startswith("@"):
        return sel
    out = []
    for p in split_top(sel):
        out.append(p if SHIELD in p else p + SHIELD)
    return ",\n  ".join(out)


def importantize(body):
    """Add !important to every declaration so shielded rules beat managed tail."""
    out, buf, depth, quote = [], [], 0, None
    for ch in body:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth -= 1
            buf.append(ch)
        elif ch == ";" and depth == 0:
            decl = "".join(buf).strip()
            if decl and ": " in decl and "!important" not in decl:
                decl += " !important"
            out.append(decl + ";\n  ")
            buf = []
        else:
            buf.append(ch)
    decl = "".join(buf).strip()
    if decl and "!important" not in decl:
        decl += " !important"
    if decl:
        out.append(decl + "\n  ")
    return "".join(out)


# Only selector / at-rule spans immediately preceding '{' are transformed;
# declaration bodies are importantized to win over managed tail sheets.
pieces = []
last = 0
for m in re.finditer(r"([^{}]+)\{", src):
    pieces.append(src[last:m.start(1)])
    pieces.append(transform(m.group(1)) + "{")
    close = src.find("}", m.end())
    if close == -1:
        pieces.append(src[m.end():])
        last = len(src)
        break
    pieces.append(importantize(src[m.end():close]))
    pieces.append("}")
    last = close + 1
pieces.append(src[last:])

header = """/* ============================================================================
   NGIS Student Portal — Classwork ZIP Redesign
   Source of truth: stitch_nexus_classwork_portal.zip (classwork_feed desktop /
   mobile + assignment_details desktop / mobile). Geometry, spacing, sizing,
   hierarchy and components match the ZIP; NGIS fonts & color palette preserved.
   Scope: body[data-page="student-assignments"]. Generated from
   scratch/classwork-portal-zip/classwork-zip.base.css via build_css.py.
   ========================================================================== */
"""
result = header + "".join(pieces)
OUT.write_text(result, encoding="utf-8")
print("wrote", OUT, len(result), "bytes; shields:", result.count(SHIELD))
