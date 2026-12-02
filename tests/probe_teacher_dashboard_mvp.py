"""
Probe: Teacher Dashboard Redesign MVP (pages/teacher/teacher.html)
Verifies the daily academic workspace: greeting hero, 4 real-data stat cards,
Today's Classes, Pending Actions, Principal Updates, Upcoming Examinations,
Academic Report Progress, School Announcements, Quick Access, states, and
responsive overflow 320–1920. Backend is mocked so the full render is testable.
"""
import json
import sys
from datetime import datetime
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8933"
URL = BASE + "/pages/teacher/teacher.html"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  — " + str(detail) if detail else ""))


TODAY_NAME = datetime.now().strftime("%A")

ME = {"data": {"teacher": {"id": "TCH-2024-042", "name": "Dr. Sarah Jenkins",
                           "department": "Mathematics"}, "classes": [], "subjects": []}}

CLASSES = {"data": [
    {"id": "cls-10a", "name": "Grade 10A", "studentCount": 32, "pendingSubmissions": 5,
     "activeAssignments": 2, "room": "Room 305"},
    {"id": "cls-11b", "name": "Grade 11B", "studentCount": 28, "pendingSubmissions": 0,
     "activeAssignments": 1, "room": "Room 210"},
], "meta": {"total": 2}}

EXAMS = {"success": True, "data": [
    {"id": "EX-1", "title": "Algebra Midterm", "subject": "Mathematics", "exam_type_label": "Midterm",
     "exam_date": "2026-12-10", "start_time": "09:00", "end_time": "10:30",
     "classes": ["Grade 10A"], "room_name": "Room 305", "status": "approved"},
    {"id": "EX-2", "title": "Geometry Quiz", "subject": "Mathematics", "exam_type_label": "Quiz",
     "exam_date": "2026-12-15", "start_time": "11:00", "end_time": "11:45",
     "classes": ["Grade 11B"], "room_name": "Room 210", "status": "draft"},
], "stats": {"total": 2}}

TIMETABLES = {"data": [
    {"id": "tt-1", "day": TODAY_NAME, "period": 1, "time": "08:00 - 08:50",
     "subject": "English Literature", "className": "Grade 10A", "teacherId": "TCH-2024-042", "room": "Room 305"},
    {"id": "tt-2", "day": TODAY_NAME, "period": 2, "time": "09:00 - 09:50",
     "subject": "Algebra", "className": "Grade 11B", "teacherId": "TCH-2024-042", "room": "Room 210"},
]}

TRANSCRIPTS = {"success": True, "data": [
    {"id": "TR-1", "workflow": "published", "studentName": "Anna Kim", "reportingPeriod": "Term 1"},
    {"id": "TR-2", "workflow": "pending_approval", "studentName": "Bo Roth", "reportingPeriod": "Term 1"},
    {"id": "TR-3", "workflow": "needs_revision", "studentName": "Chea Dara", "reportingPeriod": "Term 1"},
    {"id": "TR-4", "workflow": "draft", "studentName": "Dana Lee", "reportingPeriod": "Term 1"},
], "total": 4}

ANN = {"data": [
    {"id": "N-1", "title": "Parent-Teacher Meeting", "message": "Scheduled for Friday afternoon.",
     "audience": "all", "date": "2026-11-30", "pinned": True},
    {"id": "N-2", "title": "Exam Week Reminder", "message": "Submit all exam drafts by Monday.",
     "audience": "all", "date": "2026-11-28", "pinned": False},
], "meta": {"total": 2}}


def mock_api(route):
    path = route.request.url.split("8933", 1)[-1]
    if path.startswith("/api/teacher/me"):
        body = ME
    elif path.startswith("/api/teacher/classes"):
        body = CLASSES
    elif path.startswith("/api/teacher/exams"):
        body = EXAMS
    elif path.startswith("/api/timetables"):
        body = TIMETABLES
    elif path.startswith("/api/academic/transcripts"):
        body = TRANSCRIPTS
    elif path.startswith("/api/announcements"):
        body = ANN
    else:
        route.continue_()
        return
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.route("**/api/**", mock_api)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(1200)

        # ── A. Boot & errors ────────────────────────────────────────────────
        check("A1 no JS errors on load", not errors, errors[:2])
        check("A2 exactly one h1 (no duplicate header)", page.locator("h1").count() == 1,
              page.locator("h1").count())
        check("A3 hero greeting populated", "Dr. Sarah Jenkins" in page.inner_text("#twHeroGreeting"),
              page.inner_text("#twHeroGreeting"))
        check("A4 hero date populated", len(page.inner_text("#twHeroDate")) > 5,
              page.inner_text("#twHeroDate"))
        check("A5 hero sub shows context", "Mathematics" in page.inner_text("#twHeroSub"),
              page.inner_text("#twHeroSub"))

        # ── B. Statistics (real counts) ─────────────────────────────────────
        stats = page.locator("#twStats .tw-stat")
        check("B1 four stat cards", stats.count() == 4, stats.count())
        vals = page.eval_on_selector_all("#twStats .tw-stat-value", "els => els.map(e => e.textContent.trim())")
        check("B2 real counts (2 / 60 / 5 / 2)", vals == ["2", "60", "5", "2"], vals)
        icons = page.locator("#twStats svg").count()
        check("B3 stat icons hydrated to SVG", icons >= 4, icons)

        # ── C. Sections render real rows ────────────────────────────────────
        check("C1 Today's Classes rows", page.locator("#twTodayList .tw-row").count() >= 2,
              page.locator("#twTodayList .tw-row").count())
        check("C2 Today count badge", page.inner_text("#twTodayCount").strip() == "· 2",
              page.inner_text("#twTodayCount"))
        check("C3 Pending Actions rows", page.locator("#twPendingList .tw-row").count() >= 1,
              page.locator("#twPendingList .tw-row").count())
        check("C4 Principal Updates rows", page.locator("#twUpdatesList .tw-row").count() >= 2,
              page.locator("#twUpdatesList .tw-row").count())
        check("C5 Upcoming Exams rows", page.locator("#twExamsList .tw-row").count() == 2,
              page.locator("#twExamsList .tw-row").count())
        check("C6 Report progress rows", page.locator("#twReportProgress .tw-progress-row").count() == 4,
              page.locator("#twReportProgress .tw-progress-row").count())
        check("C7 Announcements rows", page.locator("#twAnnouncementsList .tw-row").count() == 2,
              page.locator("#twAnnouncementsList .tw-row").count())
        check("C8 no leftover skeletons", page.locator(".tw-stat--skeleton").count() == 0)

        # ── D. Quick Access (8 authorized modules, all resolvable) ───────────
        quick = page.locator(".tw-quick .tw-quick-card")
        check("D1 eight quick-access tiles", quick.count() == 8, quick.count())
        hrefs = page.eval_on_selector_all(".tw-quick .tw-quick-card", "els => els.map(e => e.getAttribute('href'))")
        bad = []
        for h in hrefs:
            r = ctx.request.get(BASE + "/pages/teacher/" + h)
            if r.status != 200:
                bad.append((h, r.status))
        check("D2 all quick-access links resolve", not bad, bad)
        check("D3 quick icons hydrated", page.locator(".tw-quick svg").count() >= 8,
              page.locator(".tw-quick svg").count())

        # ── E. Topbar (no blur) & Faculty ID modal ──────────────────────────
        bf = page.eval_on_selector(".hero-topbar", "el => getComputedStyle(el).backdropFilter")
        check("E1 topbar has no blur", bf in ("none", ""), bf)
        page.click("text=Faculty ID")
        page.wait_for_timeout(400)
        check("E2 Faculty ID modal opens", page.eval_on_selector("#idModal", "el => el.classList.contains('show')"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

        # ── F. Responsive overflow 320–1920 ─────────────────────────────────
        for w in [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920]:
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.set_viewport_size({"width": w, "height": 900})
            pg.goto(URL, wait_until="networkidle")
            pg.wait_for_timeout(700)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            iw = pg.evaluate("window.innerWidth")
            check(f"F{w} no horizontal overflow", sw <= iw + 1, f"scrollW={sw} innerW={iw}")
            check(f"F{w} no JS errors", not errs, errs[:1])
            pg.close()

        browser.close()

    # ── G. Live (unmocked) pass: states resolve, not stuck skeletons ────────
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until="networkidle")
        pg.wait_for_timeout(2500)
        check("G1 live load: no JS errors", not errs, errs[:2])
        stuck = pg.locator(".tw-stat--skeleton").count()
        check("G2 live load: no stuck skeletons", stuck == 0, stuck)
        resolved = pg.evaluate("""() => {
            const ids = ['#twTodayList','#twPendingList','#twUpdatesList','#twExamsList','#twAnnouncementsList','#twReportProgress'];
            return ids.every(s => { const el=document.querySelector(s); return el && el.children.length>0; });
        }""")
        check("G3 live load: every section resolved (row/empty/error)", resolved)
        browser.close()

    ok = all(r[1] for r in results)
    print("\n" + ("ALL PASS" if ok else "SOME FAILED") + f"  ({sum(1 for r in results if r[1])}/{len(results)})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(run())
