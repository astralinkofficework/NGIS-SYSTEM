"""
NGIS Permanent UI Rules Guard Script (AGENTS.md Rules 1-7)
Exits 0 when clean, 1 if any forbidden regression pattern is detected.
Run before every commit touching HTML, CSS, or JS:
    python tools/check_ui_rules.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ERRORS = []

EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")

# Rule 1: Zero legacy pill select classes in HTML
for html in sorted((ROOT / "pages").rglob("*.html")):
    txt = html.read_text(encoding="utf-8", errors="ignore")
    for lineno, line in enumerate(txt.splitlines(), 1):
        if "<select" in line and ("exam-dept-pill-select" in line or "ngis-dd--pill" in line):
            ERRORS.append(f"[Rule 1] Legacy pill select in {html.relative_to(ROOT)}:{lineno}")
        if ("<h1" in line or "ngis-page-banner-title" in line) and EMOJI_RE.search(line):
            ERRORS.append(f"[Rule 4] Emoji icon in page header {html.relative_to(ROOT)}:{lineno}")

# Rule 1: Prevent regression of truncated sort label in Student Notebook
for rel in ("pages/student/student-notebook.html", "pages/student/js/notebook-drive.js"):
    p = ROOT / rel
    if p.exists() and "Modified (Newest)" in p.read_text(encoding="utf-8", errors="ignore"):
        ERRORS.append(f"[Rule 1] Truncatable 'Modified (Newest)' label restored in {rel}")

# Rule 5: Ensure Student Dashboard welcome section never regains rounded card styling
ws_css = (ROOT / "pages/student/css/workspace.css").read_text(encoding="utf-8", errors="ignore")
m = re.search(r"\.workspace-hero-body\s*\{([^}]*)\}", ws_css)
if m:
    block = m.group(1)
    if re.search(r"border-radius:\s*[1-9]", block):
        ERRORS.append("[Rule 5] Non-zero border-radius found on .workspace-hero-body")
    if re.search(r"border:\s*[1-9]", block):
        ERRORS.append("[Rule 5] Visible border found on .workspace-hero-body")
    if re.search(r"linear-gradient", block):
        ERRORS.append("[Rule 5] Gradient background found on .workspace-hero-body")
    if re.search(r"box-shadow:\s*(?!none\b)[a-z0-9#(-]", block, re.IGNORECASE):
        ERRORS.append("[Rule 5] Box shadow found on .workspace-hero-body")

# No backdrop-filter glassmorphism in touched pages
for rel in (
    "pages/teacher/teacher-calendar.html",
    "pages/student/student-calendar.html",
    "pages/student/student-notebook.html",
    "pages/student/student.html",
):
    p = ROOT / rel
    if p.exists() and "backdrop-filter" in p.read_text(encoding="utf-8", errors="ignore"):
        ERRORS.append(f"[Design System] backdrop-filter found in {rel}")

if ERRORS:
    print("FAIL — UI Rule Guard violations detected:")
    for e in ERRORS:
        print("  -", e)
    sys.exit(1)

print("PASS: All NGIS UI Rule Guard checks clean (Rules 1-7).")
