"""Build assets/css/global-ui-compact.css and assets/css/student-pill-ui.css.

Each output is shielded with eight chained :not(#__x_a__)..:not(#__x_h__)
guards plus !important so the shared optimization layer wins over every
managed tail sheet and page-local ZIP stylesheet.
"""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM")
SRC_DIR = ROOT / "scratch/ui-opt"

TARGETS = [
    ("global-ui-compact.base.css", "global-ui-compact.css", "uo", "Global Compact Shell & Responsive Standards"),
    ("student-pill-ui.base.css", "student-pill-ui.css", "sp", "Student Portal Pill Toolbar & Tab Standard"),
]


def shield_for(tag):
    return "".join(":not(#__%s_%s__)" % (tag, c) for c in "abcdefgh")


def split_top(sel):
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


def transform_selector(sel, shield):
    out = []
    for p in split_top(sel.strip()):
        if p.startswith("@"):
            out.append(p)
        elif shield in p:
            out.append(p)
        else:
            out.append(p + shield)
    return ",\n  ".join(out)


def split_decls(body):
    parts, buf, depth, quote = [], [], 0, None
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
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return parts


def importantize_decl(decl):
    d = decl.strip()
    if not d:
        return ""
    if ": " in d and "!important" not in d:
        d += " !important"
    return d + ";\n  "


def process_block(text, shield):
    out = []
    i = 0
    n = len(text)
    while i < n:
        brace = text.find("{", i)
        if brace == -1:
            out.append(text[i:])
            break
        prelude = text[i:brace].strip()
        depth = 1
        j = brace + 1
        quote = None
        while j < n and depth > 0:
            ch = text[j]
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            j += 1
        inner = text[brace + 1:j - 1]
        if prelude.startswith("@media") or prelude.startswith("@supports"):
            out.append(prelude + " {\n")
            out.append(process_block(inner, shield))
            out.append("}\n")
        elif prelude.startswith("@"):
            out.append(prelude + " {" + inner + "}\n")
        else:
            sel = transform_selector(prelude, shield)
            decls = "".join(importantize_decl(d) for d in split_decls(inner))
            out.append(sel + " {\n  " + decls + "}\n")
        i = j
    return "".join(out)


for base_name, out_name, tag, title in TARGETS:
    shield = shield_for(tag)
    raw = (SRC_DIR / base_name).read_text(encoding="utf-8")
    src = re.sub(r"/\*[\s\S]*?\*/", "", raw)
    header = ("/* " + "=" * 76 + "\n   NGIS — " + title + "\n"
              "   Generated from scratch/ui-opt/" + base_name + " via build_css.py.\n"
              "   Do not edit the generated file by hand.\n   " + "=" * 76 + " */\n")
    result = header + process_block(src, shield)
    out = ROOT / "assets/css" / out_name
    out.write_text(result, encoding="utf-8")
    print("wrote", out, len(result), "bytes; shields:", result.count(shield))
