"""Normalize Google Fonts imports and shared typography/icon assets across HTML pages."""
import os
import re
from pathlib import Path

ROOT = Path(r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM")
CANON = ("https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800"
         "&family=Kantumruy+Pro:wght@400;500;600;700"
         "&family=Material+Symbols+Outlined:opsz,wght,FILL@20..48,100..700,0..1&display=swap")
FONT_LINK_RE = re.compile(r'[ \t]*<link\b[^>]*href="https://fonts\.googleapis\.com/css2\?[^"]*"[^>]*>\s*\n?', re.I)
CINZEL_ONLY = re.compile(r"Cinzel", re.I)
LEGACY_IN_LINK = re.compile(r"Plus\+Jakarta|Inter|Red\+Hat|Instrument|Spline|Manrope|Merriweather", re.I)

changed = []
for p in sorted(list((ROOT / "pages").rglob("*.html")) + [ROOT / "index.html", ROOT / "404.html"]):
    txt = p.read_text(encoding="utf-8")
    orig = txt

    links = FONT_LINK_RE.findall(txt)
    if links:
        def prune(m):
            ln = m.group(0)
            if CINZEL_ONLY.search(ln) and not LEGACY_IN_LINK.search(ln):
                return ln  # preserve Cinzel-only crest link
            return ""
        txt = FONT_LINK_RE.sub(prune, txt)
    canonical = '    <link id="ngisGoogleFonts" rel="stylesheet" href="' + CANON + '">\n'
    if 'id="ngisGoogleFonts"' not in txt:
        txt = txt.replace("</head>", canonical + "</head>", 1)

    # Standalone pages without layout.js need the centralized CSS + icon engine
    if "assets/js/layout.js" not in txt and ("/pages/" in p.as_posix()):
        prefix = "../../assets/"
        if "global-typography.css" not in txt:
            tag = f'    <link rel="stylesheet" href="{prefix}css/global-typography.css?v=2.0">\n'
            txt = txt.replace("</head>", tag + "</head>", 1)
        if "action-icons.css" not in txt:
            tag = f'    <link rel="stylesheet" href="{prefix}css/action-icons.css?v=2.0">\n'
            txt = txt.replace("</head>", tag + "</head>", 1)
        if "action-icons.js" not in txt:
            tag = f'    <script src="{prefix}js/action-icons.js?v=2.0"></script>\n'
            txt = txt.replace("</body>", tag + "</body>", 1)

    # Cache-bust existing shared typography/icon references
    txt = re.sub(r'global-typography\.css\?v=[0-9.]+', 'global-typography.css?v=2.0', txt)
    txt = re.sub(r'action-icons\.css\?v=[0-9.]+', 'action-icons.css?v=2.0', txt)
    txt = re.sub(r'action-icons\.js\?v=[0-9.]+', 'action-icons.js?v=2.0', txt)

    if txt != orig:
        p.write_text(txt, encoding="utf-8")
        changed.append(p.relative_to(ROOT).as_posix())

print(f"Normalized {len(changed)} HTML files")
for c in changed[:20]:
    print(" ", c)
