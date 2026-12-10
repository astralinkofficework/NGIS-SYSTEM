"""
Regression test suite for the Centralized Main Class & Other Classes Display Component.
Covers:
  - Student Roster table variant (collapsed, single/multi expanded, checkboxes, search, sort, pagination)
  - Student Preview Popup variant (dedicated Classes section, dead Message button removed)
  - Full Student Profile header variant (no rounded pill badge wrapper, structured enrollment info)
  - Enrollment edge cases (0 additional classes, 1 additional class, multiple additional classes,
    missing Main Class, loading & unavailable states, department-specific class context)
  - Rapid clicks, keyboard accessibility (Enter/Space/ARIA/inert), reduced-motion behavior
  - Responsive matrix across 320px through 1920px (0 horizontal overflow, 0 bold fonts, 0 console errors)
  - Cross-portal component parity (Teacher, Principal, Admin, Student)
"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
VIEWPORTS = [
    (320, 640),
    (375, 812),
    (390, 844),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
]

passed = 0
failed = []


def check(cond, name, detail=""):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(f"{name}: {detail}" if detail else name)
        print(f"  [FAIL] {name}" + (f" -> {detail}" if detail else ""))


def seed_teacher(page):
    page.evaluate("""() => {
        localStorage.setItem('ngis_user', JSON.stringify({
            id: 'TCH-01', name: 'Dr. Sarah Jenkins', role: 'teacher', campus: 'Sensok'
        }));
        localStorage.setItem('ngis_role', 'teacher');
    }""")


def test_roster_interactions(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    seed_teacher(page)
    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
    page.wait_for_selector("#rosterTableBody tr", timeout=8000)

    # 1. Zero default <details> triangle markers
    details_count = page.locator("#rosterTableBody details.ngis-other-classes").count()
    check(details_count == 0, "roster: no legacy <details> disclosure elements", f"found {details_count}")

    # 2. Structured 2-line Main Class hierarchy (Grade primary, Department secondary)
    first_cell = page.locator("#rosterTableBody tr").first.locator("td[data-label='Class']")
    grade_txt = first_cell.locator(".ngis-sc-grade").inner_text().strip()
    dept_txt = first_cell.locator(".ngis-sc-dept").inner_text().strip()
    check(grade_txt == "Grade 11B", "roster: primary grade line is Grade 11B", repr(grade_txt))
    check(dept_txt == "Khmer Studies Department", "roster: secondary dept line is Khmer Studies Department", repr(dept_txt))

    # 3. Thin outlined SVG chevron icon inside toggle button
    chevron = first_cell.locator(".ngis-oc-toggle svg.ngis-oc-chevron")
    check(chevron.count() == 1, "roster: thin SVG chevron exists")
    check(chevron.get_attribute("stroke-width") == "1.5", "roster: chevron stroke-width is 1.5")

    # 4. Collapsed by default with proper ARIA + inert
    toggle0 = first_cell.locator(".ngis-oc-toggle")
    check(toggle0.get_attribute("aria-expanded") == "false", "roster: collapsed by default")
    panel_id = toggle0.get_attribute("aria-controls")
    check(bool(panel_id), "roster: aria-controls points to panel id")
    panel0 = page.locator(f"#{panel_id}")
    check(panel0.get_attribute("aria-hidden") == "true", "roster: collapsed panel aria-hidden=true")
    check(panel0.get_attribute("inert") is not None, "roster: collapsed panel has inert")

    # 5. Table DOM node stability + checkbox preservation + modal NOT opened on expand
    page.locator("#rosterTableBody tr").first.locator("input[type='checkbox']").check()
    page.evaluate("() => { window.__firstRowRef = document.querySelector('#rosterTableBody tr'); }")
    toggle0.click()
    page.wait_for_timeout(320)
    same_row = page.evaluate("() => window.__firstRowRef === document.querySelector('#rosterTableBody tr')")
    check(same_row, "roster: expanding Other Classes does NOT rebuild table DOM")
    check(toggle0.get_attribute("aria-expanded") == "true", "roster: expanded aria-expanded=true")
    check(panel0.get_attribute("aria-hidden") == "false", "roster: expanded panel aria-hidden=false")
    check(panel0.get_attribute("inert") is None, "roster: expanded panel removes inert")
    check(page.locator("#studentDetailModal").evaluate("el => el.classList.contains('hidden')"),
          "roster: expanding Other Classes does NOT trigger row preview modal")
    check(page.locator("#rosterTableBody tr").first.locator("input[type='checkbox']").is_checked(),
          "roster: checkbox selection preserved after expansion")

    # 6. Multiple expanded records & multiple Additional Classes as separate structured rows
    second_cell = page.locator("#rosterTableBody tr").nth(1).locator("td[data-label='Class']")
    toggle1 = second_cell.locator(".ngis-oc-toggle")
    check("Other Classes (2)" in toggle1.inner_text(), "roster: multi-class count shows Other Classes (2)", toggle1.inner_text())
    toggle1.click()
    page.wait_for_timeout(320)
    items = second_cell.locator(".ngis-oc-item")
    check(items.count() == 2, "roster: Bormey Sen renders 2 separate Additional Class rows", str(items.count()))
    check(toggle0.get_attribute("aria-expanded") == "true", "roster: expanding row 2 keeps row 1 expanded")

    # 7. Student with NO Additional Classes never displays Other Classes (0)
    page.fill("#rosterSearchInput", "Heng Piseth")
    page.wait_for_timeout(250)
    no_other_cell = page.locator("#rosterTableBody tr").first.locator("td[data-label='Class']")
    check(no_other_cell.locator(".ngis-other-classes").count() == 0,
          "roster: 0 additional classes hides Other Classes disclosure completely")
    check("Other Classes (0)" not in no_other_cell.inner_text(), "roster: never shows Other Classes (0)")
    page.fill("#rosterSearchInput", "")
    page.wait_for_timeout(250)

    # 8. Rapid clicks (10 clicks -> returns to collapsed cleanly with 0 stuck height)
    t_rapid = page.locator("#rosterTableBody tr").first.locator(".ngis-oc-toggle")
    for _ in range(10):
        t_rapid.click()
    page.wait_for_timeout(350)
    check(t_rapid.get_attribute("aria-expanded") == "false", "roster: 10 rapid clicks return to collapsed state")
    collapsed_h = page.locator("#rosterTableBody tr").first.locator(".ngis-oc-collapse").bounding_box()["height"]
    check(collapsed_h <= 1.5, "roster: collapsed height returns to 0px after rapid clicks", f"h={collapsed_h}")

    # 9. Keyboard navigation (Enter & Space)
    t_rapid.focus()
    page.keyboard.press("Enter")
    page.wait_for_timeout(280)
    check(t_rapid.get_attribute("aria-expanded") == "true", "roster: keyboard Enter expands Other Classes")
    page.keyboard.press("Space")
    page.wait_for_timeout(280)
    check(t_rapid.get_attribute("aria-expanded") == "false", "roster: keyboard Space collapses Other Classes")

    # 10. Department-specific class filter preserves enrollment context (not Main Class override)
    page.select_option("#rosterClassFilter", "cls-11b")
    page.wait_for_timeout(250)
    bopha_row = page.locator("#rosterTableBody tr", has_text="Bopha Devi").first
    check(bopha_row.count() == 1, "roster: Bopha Devi appears in English Grade 11B filter")
    bopha_dept = bopha_row.locator("td[data-label='Class'] .ngis-sc-dept").inner_text().strip()
    check(bopha_dept == "English Department",
          "roster: department-specific filter displays English Department enrollment, not Khmer Main Class", bopha_dept)
    check(bopha_row.locator(".ngis-other-classes").count() == 0,
          "roster: department-specific filter omits Other Classes toggle")
    page.select_option("#rosterClassFilter", "ALL")
    page.wait_for_timeout(250)

    # 11. Sorting & pagination work cleanly after expansion
    page.locator("#rosterTableBody tr").first.locator(".ngis-oc-toggle").click()
    page.select_option("#rosterSortBy", "gpa_desc")
    page.wait_for_timeout(250)
    check(page.locator("#rosterTableBody tr").count() > 0, "roster: sorting after expansion succeeds")
    next_btn = page.locator(".ngis-pag-next:not(.is-disabled)")
    if next_btn.count() > 0:
        next_btn.first.click()
        page.wait_for_timeout(250)
        check(page.locator("#rosterTableBody tr").count() > 0, "roster: pagination after expansion succeeds")

    # 12. Student Preview Popup variant
    page.evaluate("() => openStudentModal('SID-demo-02')")
    page.wait_for_timeout(250)
    modal = page.locator("#studentDetailModal")
    check(modal.is_visible(), "popup: student preview modal opens")
    check(modal.locator("#modalBtnMessage").count() == 0, "popup: dead Message button permanently removed")
    check(modal.locator("#modalBtnFullProfile").is_visible(), "popup: View Full Profile button visible")
    check(modal.locator("section[aria-label='Student Classes']").is_visible(), "popup: dedicated Classes section present")
    check(modal.locator(".ngis-sc--popup .ngis-sc-eyebrow").inner_text().strip().upper() == "MAIN CLASS",
          "popup: Main Class eyebrow label shown")
    modal_toggle = modal.locator(".ngis-oc-toggle")
    modal_toggle.click()
    page.wait_for_timeout(320)
    check(modal.locator(".ngis-oc-item").count() == 2, "popup: expands 2 separate Additional Class rows")
    page.evaluate("() => closeStudentModal()")

    # 13. Component API edge cases (missing Main Class, loadingHtml, unavailableHtml)
    edge = page.evaluate("""() => {
        const missingHtml = NGISStudentClasses.html({
            id: 'missing-test',
            additionalClasses: [{ classId: 'c1', className: 'Grade 9A', department: 'English Department' }]
        }, { variant: 'table', live: false });
        const div = document.createElement('div');
        div.innerHTML = missingHtml;
        return {
            mainText: div.querySelector('.ngis-main-class-label')?.innerText.trim() || '',
            otherCount: div.querySelectorAll('.ngis-oc-item').length,
            loadingHasStatus: NGISStudentClasses.loadingHtml('table').includes('role="status"'),
            unavailHasText: NGISStudentClasses.unavailableHtml().includes('Class information unavailable'),
        };
    }""")
    check("Main class not assigned" in edge["mainText"],
          "api: missing Main Class shows unassigned message and NEVER promotes Additional Class", edge["mainText"])
    check("Grade 9A" not in edge["mainText"], "api: Additional Class not promoted into Main Class slot")
    check(edge["otherCount"] == 1, "api: Additional Class preserved when Main Class missing")
    check(edge["loadingHasStatus"], "api: loadingHtml emits accessible status skeleton")
    check(edge["unavailHasText"], "api: unavailableHtml emits clean unavailable message")

    check(len(errors) == 0, "roster: 0 runtime console/page errors", str(errors))
    ctx.close()


def test_profile_and_viewports(browser):
    for w, h in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

        # A. Teacher Student Profile (with 2 Additional Classes: SID-demo-02)
        page.goto(f"{BASE}/pages/teacher/teacher-student-profile.html?id=SID-demo-02", wait_until="domcontentloaded")
        seed_teacher(page)
        page.goto(f"{BASE}/pages/teacher/teacher-student-profile.html?id=SID-demo-02", wait_until="networkidle")
        page.wait_for_selector("#profileContent:not(.hidden)", timeout=8000)

        # Expand Other Classes
        toggle = page.locator("#studentCohortBadge .ngis-oc-toggle")
        check(toggle.count() == 1, f"profile {w}x{h}: Other Classes toggle present")
        toggle.click()
        page.wait_for_timeout(300)

        m = page.evaluate("""() => {
            const ov = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth;
            const host = document.getElementById('studentCohortBadge');
            const cs = host ? getComputedStyle(host) : null;
            const bolds = Array.from(document.querySelectorAll('.ngis-student-classes *')).filter(el => {
                const fw = parseInt(getComputedStyle(el).fontWeight, 10);
                return fw > 500;
            }).length;
            const hasDetails = document.querySelectorAll('.ngis-student-classes details').length;
            return {
                ov,
                bg: cs ? cs.backgroundColor : '',
                radius: cs ? cs.borderRadius : '',
                bolds,
                hasDetails,
                items: document.querySelectorAll('#studentCohortBadge .ngis-oc-item').length,
                eyebrow: (document.querySelector('#studentCohortBadge .ngis-sc-eyebrow')?.innerText || '').trim(),
            };
        }""")
        check(m["ov"] <= 1, f"profile {w}x{h}: 0 horizontal overflow", f"ov={m['ov']}")
        check(m["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), f"profile {w}x{h}: no green badge background wrapper", m["bg"])
        check(m["radius"] != "9999px", f"profile {w}x{h}: not pill-shaped badge", m["radius"])
        check(m["bolds"] == 0, f"profile {w}x{h}: 0 bold font weights inside class component")
        check(m["hasDetails"] == 0, f"profile {w}x{h}: 0 legacy <details> elements")
        check(m["items"] == 2, f"profile {w}x{h}: 2 additional classes rendered")
        check(m["eyebrow"].upper() == "MAIN CLASS", f"profile {w}x{h}: Main Class eyebrow visible")

        # B. Teacher Roster at same viewport
        page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
        page.wait_for_selector("#rosterTableBody tr", timeout=8000)
        page.locator("#rosterTableBody .ngis-oc-toggle").first.click()
        page.wait_for_timeout(300)
        ov_roster = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
        check(ov_roster <= 1, f"roster {w}x{h}: 0 horizontal overflow after expand", f"ov={ov_roster}")

        # C. Preview popup at key mobile/desktop widths
        if w in (320, 375, 768, 1440):
            page.evaluate("() => openStudentModal('SID-demo-02')")
            page.wait_for_timeout(200)
            page.locator("#studentDetailModal .ngis-oc-toggle").click()
            page.wait_for_timeout(300)
            ov_pop = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
            check(ov_pop <= 1, f"popup {w}x{h}: 0 horizontal overflow when expanded", f"ov={ov_pop}")

        check(len(errors) == 0, f"viewport {w}x{h}: 0 console/page errors", str(errors))
        ctx.close()


def test_reduced_motion(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    seed_teacher(page)
    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
    page.wait_for_selector("#rosterTableBody .ngis-oc-toggle", timeout=8000)
    durations = page.evaluate("""() => {
        const chev = document.querySelector('.ngis-oc-chevron');
        const col = document.querySelector('.ngis-oc-collapse');
        return {
            chevron: chev ? getComputedStyle(chev).transitionDuration : '',
            collapse: col ? getComputedStyle(col).transitionDuration : '',
        };
    }""")
    check(durations["chevron"] == "0s" and durations["collapse"] == "0s",
          "reduced-motion: transitions disabled cleanly", str(durations))
    ctx.close()


def test_cross_portal_smoke(browser):
    for role, path in [
        ("admin", "pages/admin/admin-campus.html"),
        ("principal", "pages/principal/principal-student-profiles.html"),
        ("student", "pages/student/student-profile.html"),
    ]:
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        page_errors = []
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(f"{BASE}/{path}", wait_until="domcontentloaded")
        page.evaluate(f"""() => {{
            localStorage.setItem('ngis_user', JSON.stringify({{ id: 'QA-1', name: 'QA User', role: '{role}' }}));
            localStorage.setItem('ngis_role', '{role}');
        }}""")
        page.goto(f"{BASE}/{path}", wait_until="networkidle")
        page.wait_for_timeout(300)
        has_api = page.evaluate("() => Boolean(window.NGISStudentClasses && typeof window.NGISStudentClasses.html === 'function' && typeof window.NGISStudentClasses.toggle === 'function')")
        check(has_api, f"portal {role} ({path}): NGISStudentClasses loaded")
        check(len(page_errors) == 0, f"portal {role} ({path}): 0 pageerrors", str(page_errors))
        ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_roster_interactions(browser)
            test_profile_and_viewports(browser)
            test_reduced_motion(browser)
            test_cross_portal_smoke(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
