"""Generate assets/css/departments-zip.css from scratch/depts-zip/departments-zip.base.css.

Adds eight chained :not(#__dp_a__)..:not(#__dp_h__) shields and !important to
every declaration so the ZIP-derived layer beats the managed tail stylesheets
injected late by assets/js/layout.js (global-typography, student-stitch,
global-layout-system, ngis-select, native-ui, ...).
"""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM")
BASE = ROOT / "scratch/depts-zip/departments-zip.base.css"
OUT = ROOT / "assets/css/departments-zip.css"

SHIELD = (":not(#__dp_a__):not(#__dp_b__):not(#__dp_c__):not(#__dp_d__)"
          ":not(#__dp_e__):not(#__dp_f__):not(#__dp_g__):not(#__dp_h__)"
          ":not(#__dp_i__)")

raw = BASE.read_text(encoding="utf-8")
src = re.sub(r"/\*[\s\S]*?\*/", "", raw)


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


def transform_selector(sel):
    out = []
    for p in split_top(sel.strip()):
        if p.startswith("@"):
            out.append(p)
        elif SHIELD in p:
            out.append(p)
        else:
            out.append(p + SHIELD)
    return ",\n  ".join(out)


def importantize_decl(decl):
    d = decl.strip()
    if not d:
        return ""
    if ": " in d and "!important" not in d:
        d += " !important"
    return d + ";\n  "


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


def process_block(text):
    """Recursively transform a CSS block (rules or nested at-rules)."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        brace = text.find("{", i)
        if brace == -1:
            out.append(text[i:])
            break
        prelude = text[i:brace].strip()
        # find matching closing brace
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
            out.append(process_block(inner))
            out.append("}\n")
        elif prelude.startswith("@"):
            out.append(prelude + " {" + inner + "}\n")
        else:
            sel = transform_selector(prelude)
            decls = "".join(importantize_decl(d) for d in split_decls(inner))
            out.append(sel + " {\n  " + decls + "}\n")
        i = j
    return "".join(out)


header = """/* ============================================================================
   NGIS — Department Hub (ZIP Redesign)
   Source of truth: stitch_nexus_classwork_portal (3).zip
     - khmer_department_hub_fresh_redesign (desktop/tablet >=768px)
     - khmer_department_hub_mobile (<768px)
   Geometry, spacing, sizing, hierarchy and components match the ZIP;
   NGIS fonts (Plus Jakarta Sans / Kantumruy Pro) and palette (#176B45,
   #F7F9F7, #F0F4F6, #29352E) preserved.
   Scope: body[data-page="department"]. Generated from
   scratch/depts-zip/departments-zip.base.css via build_css.py.
   ========================================================================== */
"""
result = header + process_block(src)
OUT.write_text(result, encoding="utf-8")
print("wrote", OUT, len(result), "bytes; shields:", result.count(SHIELD))
