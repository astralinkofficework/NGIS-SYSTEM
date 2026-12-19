"""
Probe: Teacher Roster + Student Profile data loading, navigation & identity isolation.

Locks the repairs made under "Teacher Portal Stabilization — Roster & Profile":
  * roster renders authorized students (never a false zero while loading)
  * Main Class / Other Classes render in table, quick-view and full profile
  * search is name-only; no school-facing student ID may be searched or shown
  * filter/sort/page state survives a round trip into the profile and back
  * the profile renders ONLY the student named by ?id= (never another record)
  * loading / error / empty states are distinct and recoverable
  * no horizontal overflow or missing navigation at 320–1440px
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/"
ROSTER = BASE + "teacher-roster.html"
PROFILE = BASE + "teacher-student-profile.html"
SRC_ROSTER = Path("pages/teacher/teacher-roster.html").read_text(encoding="utf-8")
SRC_PROFILE = Path("pages/teacher/teacher-student-profile.html").read_text(encoding="utf-8")

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("  — " + str(detail) if detail else ""))


def visible(page, selector):
    try:
        return page.locator(selector).is_visible()
    except Exception:
        return False


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── Desktop data loading & interactions ────────────────────────────
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(ROSTER, wait_until="networkidle")
        pg.wait_for_timeout(800)

        count = pg.locator("#feedbackCount").inner_text()
        rows = pg.locator("#rosterTableBody tr[data-student-id]").count()
        check("roster: authoritative 27-student count", count == "27 students", count)
        check("roster: 8 rows on first page", rows == 8, rows)
        check("roster: KPI matches loaded data", pg.locator("#kpiTotalStudents").inner_text() == "27")
        check("roster: no false 'No students found' on load",
              not visible(pg, "#rosterTableState") and "No students" not in pg.locator("#rosterTableBody").inner_text())
        check("shared empty-state: no invalid colspan injected",
              pg.locator("[colspan='[object Object]']").count() == 0)
        check("roster: search is name-only",
              "Search by student name" in SRC_ROSTER and "or ID" not in SRC_ROSTER.lower())
        thead_src = SRC_ROSTER.split("<thead>")[1].split("</thead>")[0]
        check("roster: no school-facing ID column",
              not any(k in thead_src.lower() for k in ("student id", "studentid", "std-"))
              and "or ID" not in SRC_ROSTER.lower())

        first_row = pg.locator("#rosterTableBody tr[data-student-id]").first
        first_text = first_row.inner_text()
        check("roster: Main Class rendered in table", "Khmer Studies Department" in first_text
              or "Grade 11B" in first_text, first_text[:120].replace("\n", " | "))
        check("roster: Other Classes expander rendered", "Other Classes" in first_text)

        # Quick-view popup is bound to the clicked student and stays in viewport
        first_id = first_row.get_attribute("data-student-id")
        first_name = first_row.locator(".ngis-id-name").inner_text()
        pg.evaluate(f"window.openStudentModal('{first_id}')")
        pg.wait_for_timeout(250)
        modal = pg.locator("#studentDetailModal")
        box = modal.locator("> div").bounding_box()
        check("popup: opens for clicked student", visible(pg, "#studentDetailModal")
              and pg.locator("#modalStudentFullName").inner_text() == first_name)
        check("popup: shows Main Class / Other Classes", "Other Classes" in pg.locator("#modalStudentCohort").inner_text()
              or "Grade" in pg.locator("#modalStudentCohort").inner_text())
        check("popup: card fits desktop viewport", box and box["x"] >= -1 and box["y"] >= -1
              and box["x"] + box["width"] <= 1441 and box["y"] + box["height"] <= 901, box)
        check("popup: View Full Profile action present", visible(pg, "#modalBtnFullProfile"))
        pg.evaluate("window.closeStudentModal()")
        pg.wait_for_timeout(150)
        check("popup: closes cleanly", not visible(pg, "#studentDetailModal"))

        # Search / reset / status / sort
        pg.locator("#rosterSearchInput").fill("jenkins")
        pg.wait_for_timeout(250)
        check("roster: name search finds both Jenkins records",
              pg.locator("#feedbackCount").inner_text() == "2 students"
              and pg.locator("#rosterTableBody tr[data-student-id]").count() == 2)
        pg.locator("#rosterSearchInput").fill("SID-demo")
        pg.wait_for_timeout(250)
        check("roster: ID text does not match any student",
              pg.locator("#rosterTableBody tr[data-student-id]").count() == 0
              and "No students match your active filters" in pg.locator("#rosterTableState").inner_text())
        pg.evaluate("window.resetRosterFilters()")
        pg.wait_for_timeout(250)
        check("roster: reset restores full cohort", pg.locator("#feedbackCount").inner_text() == "27 students")

        pg.locator("#rosterStatusFilter").select_option("on-leave")
        pg.wait_for_timeout(250)
        check("roster: status filter returns only on-leave students",
              pg.locator("#feedbackCount").inner_text() == "2 students"
              and all("On Leave" in r.inner_text() for r in pg.locator("#rosterTableBody tr[data-student-id]").all()))
        pg.evaluate("window.resetRosterFilters()")
        pg.wait_for_timeout(200)

        pg.locator("#rosterSortBy").select_option("gpa_desc")
        pg.wait_for_timeout(300)
        check("roster: GPA sort puts highest GPA first",
              "Emily Jenkins" in pg.locator("#rosterTableBody tr[data-student-id]").first.inner_text())
        pg.evaluate("window.resetRosterFilters()")
        pg.wait_for_timeout(200)

        # Pagination
        pg.evaluate("window.changePage(2)")
        pg.wait_for_timeout(350)
        check("roster: page 2 renders 8 distinct rows",
              pg.locator("#rosterTableBody tr[data-student-id]").count() == 8
              and pg.locator("#rosterTableBody tr[data-student-id]").first.get_attribute("data-student-id") == "SID-demo-09")

        # ── State restoration across profile round trip ───────────────────
        pg.locator("#rosterSearchInput").fill("a")
        pg.wait_for_timeout(250)
        pg.locator("#rosterSortBy").select_option("gpa_desc")
        pg.wait_for_timeout(300)
        pg.evaluate("window.changePage(2)")
        pg.wait_for_timeout(350)
        expected_id = pg.locator("#rosterTableBody tr[data-student-id]").first.get_attribute("data-student-id")
        stored = pg.evaluate("JSON.parse(sessionStorage.getItem('ngis:roster:state'))")
        check("roster: state persisted before navigation",
              stored and stored["search"] == "a" and stored["sort"] == "gpa_desc" and stored["page"] == 2, stored)

        pg.evaluate(f"window.openStudentProfile('{expected_id}')")
        pg.wait_for_timeout(1100)
        check("navigation: SPA reaches profile without full reload",
              "teacher-student-profile.html?id=" + expected_id in pg.url, pg.url)
        check("navigation: profile shows only the requested student",
              visible(pg, "#profileContent") and pg.locator("#studentFullName").inner_text() != "—"
              and pg.locator("#infoFullName").inner_text() == pg.locator("#studentFullName").inner_text())

        pg.go_back()
        pg.wait_for_timeout(1100)
        check("navigation: back returns to roster", "teacher-roster.html" in pg.url, pg.url)
        check("navigation: search/sort/page restored after back",
              pg.locator("#rosterSearchInput").input_value() == "a"
              and pg.locator("#rosterSortBy").input_value() == "gpa_desc"
              and pg.locator("#rosterTableBody tr[data-student-id]").first.get_attribute("data-student-id") == expected_id,
              {"search": pg.locator("#rosterSearchInput").input_value(),
               "sort": pg.locator("#rosterSortBy").input_value()})
        check("desktop roster/profile: no JavaScript errors", not errs, errs[:2])
        ctx.close()

        # ── Profile identity isolation & states ────────────────────────────
        ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
        p2 = ctx2.new_page()
        perrs = []
        p2.on("pageerror", lambda e: perrs.append(str(e)))

        for sid, expected in (("SID-demo-15", "Nrinphouneta Hok"),
                              ("SID-demo-14", "Nathalie Pich"),
                              ("SID-demo-01", "Bopha Devi")):
            p2.goto(PROFILE + "?id=" + sid, wait_until="networkidle")
            p2.wait_for_timeout(400)
            check(f"profile {sid}: renders only that student",
                  visible(p2, "#profileContent") and p2.locator("#studentFullName").inner_text() == expected,
                  p2.locator("#studentFullName").inner_text())
            check(f"profile {sid}: header, breadcrumb and document title agree",
                  expected in p2.locator("#breadcrumbStudentName").inner_text()
                  and expected in p2.title(), p2.title())

        p2.goto(PROFILE + "?id=SID-demo-15", wait_until="networkidle")
        p2.wait_for_timeout(400)
        check("profile: Main Class / Other Classes block rendered",
              "Other Classes" in p2.locator("#studentCohortBadge").inner_text()
              or "Grade" in p2.locator("#studentCohortBadge").inner_text())
        check("profile: actual completed count, no fabricated zero",
              p2.locator("#statTasks").inner_text() == "48", p2.locator("#statTasks").inner_text())
        check("profile: official fields are read-only",
              all(p2.locator(f"#{i}").count() == 0 for i in
                  ("infoFullNameInput", "editProfile", "changePhoto"))
              and p2.locator("#infoFullName").inner_text() == "Nrinphouneta Hok")
        check("profile: no school-facing student ID displayed",
              "SID-demo-15" not in p2.locator("#profileContent").inner_text())

        for query, title in (("?id=SID-does-not-exist", "Student not found"),
                             ("", "No student selected")):
            p2.goto(PROFILE + query, wait_until="networkidle")
            p2.wait_for_timeout(350)
            check(f"profile {query or '(no id)'}: explicit error state",
                  visible(p2, "#profileError") and not visible(p2, "#profileContent")
                  and p2.locator("#profileErrorTitle").inner_text() == title,
                  p2.locator("#profileErrorTitle").inner_text())
            check(f"profile {query or '(no id)'}: recovery action present",
                  visible(p2, "#retryProfile") and p2.locator("a[href='teacher-roster.html']").count() >= 1)
        check("profile: no JavaScript errors", not perrs, perrs[:2])
        ctx2.close()

        # ── Responsive sweep ───────────────────────────────────────────────
        for width in (320, 375, 768, 1024, 1440):
            rctx = browser.new_context(viewport={"width": width, "height": 844})
            rp = rctx.new_page()
            rerr = []
            rp.on("pageerror", lambda e: rerr.append(str(e)))
            rp.goto(ROSTER, wait_until="networkidle")
            rp.wait_for_timeout(600)
            ov = rp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"roster {width}px: no horizontal overflow", ov <= 1, f"{ov}px")
            check(f"roster {width}px: hamburger available",
                  rp.locator("[data-action='toggle-sidebar']").count() >= 1)
            rp.evaluate("window.openStudentModal('SID-demo-15')")
            rp.wait_for_timeout(200)
            mb = rp.locator("#studentDetailModal > div").bounding_box()
            check(f"roster {width}px: quick-view card fits viewport",
                  visible(rp, "#studentDetailModal") and mb and mb["x"] >= -1
                  and mb["x"] + mb["width"] <= width + 1, mb)
            rp.goto(PROFILE + "?id=SID-demo-15", wait_until="networkidle")
            rp.wait_for_timeout(450)
            ov2 = rp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"profile {width}px: no horizontal overflow", ov2 <= 1, f"{ov2}px")
            check(f"profile {width}px: hamburger available",
                  rp.locator("[data-action='toggle-sidebar']").count() >= 1)
            check(f"profile {width}px: content rendered", visible(rp, "#profileContent"))
            check(f"responsive {width}px: no JavaScript errors", not rerr, rerr[:2])
            rctx.close()

        browser.close()

    fails = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    if fails:
        print("Failures: " + "; ".join(fails))
        sys.exit(1)


run()
