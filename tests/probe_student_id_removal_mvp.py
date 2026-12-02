#!/usr/bin/env python3
"""
MASTER MVP probe — Global Student ID Removal.
Verifies that NO school-facing Student ID (2026-STD-####, STD-####, DMO-STD,
"Student ID" labels, "…or ID…" placeholders) is rendered to users on any
key page, while internal identity keeps working (roster data, matching).

Also unit-tests bulk_reports_api.match_student_filename: ID-based matching
is gone, name-based matching still works.
"""
import json
import re
import sys
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8933"
results = []

# Visible-ID pattern: STD-#### or "Student ID" label or "or ID" placeholder
VISUAL_PAT = re.compile(
    r"(STD[-_ ]?\d{3,6}|2026-STD|DMO-STD|\bStudent ID\b|student ID\b|name or ID|or ID\u2026|, documents, or ID)",
    re.I,
)
ALLOWED_SUBSTR = ("Identity verified with the student in person")  # neutral placeholder text


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  | " + str(detail)[:140] if detail else ""))


def fetch_text(url):
    with urllib.request.urlopen(url) as r:
        return r.read().decode()


def page_payload(path):
    """Return (visible_text, full_html) for a page."""
    with urllib.request.urlopen(BASE + path, timeout=20) as r:
        html = r.read().decode()
    txt = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    txt = re.sub(r"<style[\s\S]*?</style>", " ", txt, flags=re.I)
    txt = re.sub(r"<!--[\s\S]*?-->", " ", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"data-[a-z-]+=\"[^\"]*\"", " ", txt)
    return txt, html


def run():
    # ── A. Static audit: rendered text of every portal page ────────────────
    paths = []
    import pathlib
    for p in pathlib.Path("pages").rglob("*.html"):
        paths.append("/" + p.as_posix())
    paths.append("/index.html")
    fails = []
    for path in sorted(paths):
        try:
            txt, _html = page_payload(path)
        except Exception as e:
            continue  # server-gated pages are exercised in the browser phase
        m = VISUAL_PAT.search(txt)
        if m:
            # ignore matches inside the neutral placeholder sentence
            snippet = txt[max(0, m.start() - 40):m.end() + 40].strip()
            if "Identity verified with the student in person" in snippet:
                continue
            fails.append(f"{path}: {m.group(0)!r} :: …{snippet}…")
    check(f"A1 static visible-ID audit across {len(paths)} pages", not fails, fails[:6])

    # ── B. Backend: bulk matching is name-only ─────────────────────────────
    sys.path.insert(0, ".")
    from bulk_reports_api import match_student_filename
    students = [
        {"id": "SID-000001", "name": "Nrinphouneta Hok", "nameKh": "", "classLabel": "Grade 10A"},
        {"id": "SID-000002", "name": "Sophea Chan", "nameKh": "", "classLabel": "Grade 10A"},
        {"id": "SID-000003", "name": "Virak Heng", "nameKh": "", "classLabel": "Grade 10A"},
    ]
    r1 = match_student_filename("2026-STD-0142.pdf", students)
    check("B1 ID-named file does NOT auto-match (ID system retired)",
          r1["status"] != "Matched", r1["matchType"])
    r2 = match_student_filename("Nrinphouneta Hok.pdf", students)
    check("B2 exact name file matches", r2["status"] == "Matched" and r2["studentName"] == "Nrinphouneta Hok", r2["matchType"])
    r3 = match_student_filename("sophea-chan_report.pdf", students)
    check("B3 normalized name file matches", r3["status"] == "Matched" and r3["studentName"] == "Sophea Chan", r3["matchType"])
    r4 = match_student_filename("virak.pdf", students)
    check("B4 unique token name matches", r4["status"] == "Matched" and r4["studentName"] == "Virak Heng", r4["matchType"])
    check("B5 no match reason mentions Student ID",
          all("Student ID" not in json.dumps(match_student_filename(f, students))
              for f in ["x.pdf", "2026-STD-0142.pdf", "unknown-name.pdf"]),
          "")

    # ── B2. User directory: student internal-ID search removed ────────────
    import user_management_api as um
    from types import SimpleNamespace
    _rows = [
        {"name": "Nrinphouneta Hok", "institutional_id": "SID-abcdef123456",
         "account": {"username": "n.hok"}, "assignment": "Grade 10A",
         "campus": "Sensok", "display_role": "student"},
        {"name": "Dr. Sarah Jenkins", "institutional_id": "TCH-2024-042",
         "account": {"username": "s.jenkins"}, "assignment": "Mathematics",
         "campus": "Sensok", "display_role": "teacher"},
    ]
    def _args(search):
        return SimpleNamespace(get=lambda k, d=None: {"type": "all", "search": search}.get(k, d))
    _, _r1 = um._filter_directory_rows(_rows, _args("SID-abcdef"))
    _, _r2 = um._filter_directory_rows(_rows, _args("TCH-2024-042"))
    _, _r3 = um._filter_directory_rows(_rows, _args("Nrinphouneta"))
    check("B6 student directory search by internal ID returns nothing", not _r1, [r["name"] for r in _r1])
    check("B7 teacher ID search still works (faculty IDs not retired)", len(_r2) == 1, [r["name"] for r in _r2])
    check("B8 student directory search by name works", len(_r3) == 1 and _r3[0]["name"] == "Nrinphouneta Hok")

    # ── C. Browser phase: rendered DOM text on live pages ──────────────────
    pages = [
        "/pages/teacher/teacher-roster.html",
        "/pages/teacher/teacher-reports.html",
        "/pages/teacher/teacher-submissions.html",
        "/pages/teacher/teacher-student-profile.html",
        "/pages/teacher/teacher-notifications.html",
        "/pages/student/student.html",
        "/pages/student/student-grades.html",
        "/pages/student/student-exams.html",
        "/pages/student/student-profile.html",
        "/pages/student/student-services.html",
        "/pages/admin/admin-student-assign.html",
        "/pages/admin/admin-lost-found.html",
        "/pages/admin/admin-services.html",
        "/pages/admin/admin-users.html",
        "/pages/principal/principal.html",
        "/pages/shared/transcript-viewer.html",
        "/pages/shared/exams.html",
        "/pages/shared/department.html",
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        c_fails = []
        for path in pages:
            try:
                pg.goto(BASE + path, wait_until="networkidle", timeout=25000)
                pg.wait_for_timeout(700)
            except Exception as e:
                c_fails.append(f"{path}: load error {str(e)[:60]}")
                continue
            body = pg.evaluate("document.body ? document.body.innerText : ''")
            m = VISUAL_PAT.search(body)
            if m:
                c_fails.append(f"{path}: visible {m.group(0)!r}")
        check(f"C1 live rendered text clean on {len(pages)} pages", not c_fails, c_fails[:6])
        check("C2 no JS errors across pages", not errors, errors[:3])

        # roster: table has no Student ID column; add-student uses internal id
        pg.goto(BASE + "/pages/teacher/teacher-roster.html", wait_until="networkidle")
        pg.wait_for_timeout(700)
        headers = pg.evaluate("[...document.querySelectorAll('th')].map(t=>t.innerText.trim())")
        scripts = pg.evaluate("Array.from(document.querySelectorAll('script')).map(s=>s.textContent).join(' ')")
        check("C3 roster table has no Student ID header",
              not any(h.lower() == "student id" for h in headers), [h for h in headers if "ID" in h.upper()][:3])
        gen_ok = pg.evaluate(
            "src => !/2026-STD-\\d?\\$\\{|`2026-STD-|DMO-STD-\\{|2026-STD-\\d\\$\\{|newId\\s*=\\s*`?2026/.test(src)",
            scripts)
        check("C4 roster scripts contain no STD- generation patterns", gen_ok)

        # bulk wizard placeholder (via open wizard in teacher-reports)
        pg.goto(BASE + "/pages/teacher/teacher-reports.html", wait_until="networkidle")
        pg.wait_for_timeout(700)
        ph = pg.evaluate("[...document.querySelectorAll('input[placeholder]')].map(i=>i.placeholder)")
        bad_ph = [x for x in ph if VISUAL_PAT.search(x)]
        check("C5 teacher-reports search placeholder is name-only", not bad_ph, bad_ph)
        browser.close()

    # ── D. Internal identity still intact ──────────────────────────────────
    import sqlite3
    c = sqlite3.connect(".data/academic.sqlite3")
    n_grades = c.execute("SELECT COUNT(*) FROM grades").fetchone()[0]
    n_res = c.execute("SELECT COUNT(*) FROM exam_student_results").fetchone()[0]
    check("D1 internal grade rows preserved", n_grades > 0, n_grades)
    check("D2 internal exam-result rows preserved", n_res > 0, n_res)

    fails = [r for r in results if not r[1]]
    print(f"\n==== {len(results) - len(fails)}/{len(results)} checks passed ====")
    if fails:
        print("FAILURES:")
        for n, _, d in fails:
            print("  -", n, "|", str(d)[:200])
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
