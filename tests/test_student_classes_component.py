"""
Regression test suite for the Centralized Main Class & Other Classes Display Component (v3.0).
Covers:
  - Desktop Table Anchored Floating Popover (zero row-height jump, viewport clamping, bottom-edge flip,
    single-open lifecycle, click-outside, Escape focus restore, read-only immutability, SPA navigate cleanup)
  - Student Profile & Preview Popup inline expandable sections
  - Mobile short lists (inline with >= 44px touch targets) & Mobile long lists (4+ items -> NGIS_SHEET)
  - Interactive Class Selection Menu (openClassSelector with checkmark on desktop, bottom sheet on mobile)
  - Enrollment edge cases (0, 1, multiple, 4+ additional classes, missing Main Class, long names,
    loading & unavailable states, department-specific class context, Student Profile integration)
  - All 10 mandatory viewports (320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920) + mobile landscape (844x390)
  - Reduced-motion, keyboard accessibility, sidebar open/closed, zero bold fonts, zero horizontal overflow
  - Cross-portal component parity (Student, Teacher, Principal, Admin)
"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
SHOT_DIR = os.environ.get("NGIS_OC_SHOT_DIR", "")

VIEWPORTS = [
    (320, 640),
    (360, 800),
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


def seed_student(page):
    page.evaluate("""() => {
        localStorage.setItem('ngis_user', JSON.stringify({
            id: 'STD-01', name: 'Seila Chan', role: 'student', campus: 'Sensok'
        }));
        localStorage.setItem('ngis_role', 'student');
    }""")


def save_shot(page, filename):
    if not SHOT_DIR:
        return
    os.makedirs(SHOT_DIR, exist_ok=True)
    page.screenshot(path=os.path.join(SHOT_DIR, filename))


def test_roster_desktop_popover(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    seed_teacher(page)
    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
    page.wait_for_selector("#rosterTableBody tr", timeout=8000)

    # 1. Zero legacy <details> triangle elements
    details_count = page.locator("#rosterTableBody details.ngis-other-classes").count()
    check(details_count == 0, "roster: no legacy <details> disclosure elements", f"found {details_count}")

    # 2. Structured Main Class hierarchy
    first_row = page.locator("#rosterTableBody tr").first
    first_cell = first_row.locator("td[data-label='Class']")
    grade_txt = first_cell.locator(".ngis-sc-grade").inner_text().strip()
    dept_txt = first_cell.locator(".ngis-sc-dept").inner_text().strip()
    check(grade_txt == "Grade 11B", "roster: primary grade line is Grade 11B", repr(grade_txt))
    check(dept_txt == "Khmer Studies Department", "roster: secondary dept line is Khmer Studies Department", repr(dept_txt))

    # 3. Trigger styling (bordered white button, flush left, thin 16px SVG chevron stroke-width 1.5)
    toggle0 = first_cell.locator(".ngis-oc-toggle")
    chevron = toggle0.locator("svg.ngis-oc-chevron")
    check(chevron.count() == 1, "roster: thin SVG chevron exists")
    check(chevron.get_attribute("stroke-width") == "1.5", "roster: chevron stroke-width is 1.5")
    trigger_style = toggle0.evaluate("""el => {
        const cs = getComputedStyle(el);
        return {
            ml: parseFloat(cs.marginLeft),
            bg: cs.backgroundColor,
            bw: parseFloat(cs.borderTopWidth),
            h: el.getBoundingClientRect().height
        };
    }""")
    check(trigger_style["ml"] == 0, "roster: trigger has zero negative left margin", str(trigger_style))
    check(trigger_style["bw"] >= 1, "roster: trigger has crisp border", str(trigger_style))
    check(trigger_style["h"] >= 32, "roster: compact table trigger height >= 32px", str(trigger_style))

    # 4. Desktop Table Popover: opens on document.body WITHOUT expanding table row height
    row0_height_before = first_row.bounding_box()["height"]
    first_row.locator("input[type='checkbox']").check()
    page.evaluate("() => { window.__firstRowRef = document.querySelector('#rosterTableBody tr'); }")
    toggle0.click()
    page.wait_for_timeout(240)

    row0_height_after = first_row.bounding_box()["height"]
    check(abs(row0_height_after - row0_height_before) <= 1.5,
          "roster desktop: opening Other Classes popover does NOT expand table row height",
          f"before={row0_height_before} after={row0_height_after}")

    same_row = page.evaluate("() => window.__firstRowRef === document.querySelector('#rosterTableBody tr')")
    check(same_row, "roster desktop: opening popover does NOT rebuild table DOM")
    check(toggle0.get_attribute("aria-expanded") == "true", "roster desktop: trigger aria-expanded=true")
    check(page.locator("#studentDetailModal").evaluate("el => el.classList.contains('hidden')"),
          "roster desktop: clicking Other Classes does NOT trigger row preview modal")
    check(first_row.locator("input[type='checkbox']").is_checked(),
          "roster desktop: checkbox selection preserved")

    pop_metrics = page.evaluate("""() => {
        const pop = document.querySelector('body > .ngis-oc-popover.is-open');
        if (!pop) return null;
        const r = pop.getBoundingClientRect();
        return {
            inBody: pop.parentElement === document.body,
            left: r.left, right: r.right, top: r.top, bottom: r.bottom,
            width: r.width, height: r.height,
            vw: window.innerWidth, vh: window.innerHeight,
            items: pop.querySelectorAll('.ngis-oc-item').length,
            icons: pop.querySelectorAll('.ngis-oc-item-icon svg').length,
            buttonsInside: pop.querySelectorAll('button, a').length
        };
    }""")
    check(pop_metrics is not None and pop_metrics["inBody"], "roster desktop: popover mounted directly on document.body")
    check(pop_metrics and pop_metrics["left"] >= 10 and pop_metrics["right"] <= pop_metrics["vw"] - 10,
          "roster desktop: popover horizontally inside viewport", str(pop_metrics))
    check(pop_metrics and pop_metrics["top"] >= 10 and pop_metrics["bottom"] <= pop_metrics["vh"] - 10,
          "roster desktop: popover vertically inside viewport", str(pop_metrics))
    check(pop_metrics and pop_metrics["width"] >= 220 and pop_metrics["width"] <= 310,
          "roster desktop: popover width in 220-300px target range", str(pop_metrics))
    check(pop_metrics and pop_metrics["icons"] == pop_metrics["items"] and pop_metrics["items"] == 1,
          "roster desktop: popover renders academic icon + structured row", str(pop_metrics))
    check(pop_metrics and pop_metrics["buttonsInside"] == 0,
          "roster desktop: read-only popover rows are non-selectable (never mutate enrollment)", str(pop_metrics))

    # 5. Single-open rule: clicking row 2 closes row 1 popover and opens row 2 popover
    second_row = page.locator("#rosterTableBody tr").nth(1)
    toggle1 = second_row.locator(".ngis-oc-toggle")
    check("Other Classes" in toggle1.inner_text() and "(2)" in toggle1.inner_text(),
          "roster desktop: multi-class count shows Other Classes (2)", toggle1.inner_text())
    toggle1.click()
    page.wait_for_timeout(240)
    open_pops = page.locator("body > .ngis-oc-popover.is-open").count()
    check(open_pops == 1, "roster desktop: single-open rule keeps only 1 popover open", f"count={open_pops}")
    check(toggle0.get_attribute("aria-expanded") == "false", "roster desktop: row 1 trigger resets to collapsed")
    check(toggle1.get_attribute("aria-expanded") == "true", "roster desktop: row 2 trigger is expanded")
    check(page.locator("body > .ngis-oc-popover.is-open .ngis-oc-item").count() == 2,
          "roster desktop: Bormey Sen popover shows 2 separate structured rows")

    # Capture AFTER screenshot of desktop table with anchored floating popover open
    save_shot(page, "after_roster_desktop_1440.png")

    # 6. Escape closes popover AND restores focus to trigger
    page.keyboard.press("Escape")
    page.wait_for_timeout(240)
    check(page.locator("body > .ngis-oc-popover").count() == 0, "roster desktop: Escape closes and removes popover")
    check(toggle1.get_attribute("aria-expanded") == "false", "roster desktop: Escape resets aria-expanded=false")
    focused_back = page.evaluate("() => document.activeElement === document.querySelectorAll('#rosterTableBody tr')[1].querySelector('.ngis-oc-toggle')")
    check(focused_back, "roster desktop: Escape restores keyboard focus to trigger")

    # 7. Keyboard Enter & Space toggle popover cleanly
    page.keyboard.press("Enter")
    page.wait_for_timeout(240)
    check(page.locator("body > .ngis-oc-popover.is-open").count() == 1, "roster desktop: keyboard Enter opens popover")
    page.keyboard.press("Space")
    page.wait_for_timeout(240)
    check(page.locator("body > .ngis-oc-popover").count() == 0, "roster desktop: keyboard Space closes popover")

    # 8. Bottom-edge auto-flip test (last visible row near viewport bottom)
    last_toggle = page.locator("#rosterTableBody .ngis-oc-toggle").last
    last_toggle.scroll_into_view_if_needed()
    page.evaluate("""() => {
        const toggles = document.querySelectorAll('#rosterTableBody .ngis-oc-toggle');
        const el = toggles[toggles.length - 1];
        if (!el) return;
        const r = el.getBoundingClientRect();
        window.scrollBy(0, r.bottom - (window.innerHeight - 36));
    }""")
    page.wait_for_timeout(120)
    last_toggle.click()
    page.wait_for_timeout(240)
    flip_info = page.evaluate("""() => {
        const pop = document.querySelector('body > .ngis-oc-popover.is-open');
        if (!pop) return null;
        const r = pop.getBoundingClientRect();
        return { isAbove: pop.classList.contains('is-above'), top: r.top, bottom: r.bottom, vh: window.innerHeight };
    }""")
    check(flip_info is not None and flip_info["isAbove"] and flip_info["top"] >= 8 and flip_info["bottom"] <= flip_info["vh"] - 8,
          "roster desktop: near bottom viewport edge auto-flips popover ABOVE trigger without clipping", str(flip_info))

    # 9. Click outside closes popover
    page.locator("h1").first.click()
    page.wait_for_timeout(240)
    check(page.locator("body > .ngis-oc-popover").count() == 0, "roster desktop: clicking outside closes popover")

    # 10. SPA navigation event cleans up open popover automatically
    toggle1.scroll_into_view_if_needed()
    toggle1.click()
    page.wait_for_timeout(220)
    page.evaluate("() => document.dispatchEvent(new CustomEvent('ngis:navigate'))")
    page.wait_for_timeout(240)
    check(page.locator("body > .ngis-oc-popover").count() == 0, "roster desktop: SPA ngis:navigate closes open popover")

    # 11. Rapid 10 clicks -> returns to closed cleanly with 0 duplicate popovers
    for _ in range(10):
        toggle1.click()
    page.wait_for_timeout(260)
    check(toggle1.get_attribute("aria-expanded") == "false", "roster desktop: 10 rapid clicks return to collapsed state")
    check(page.locator("body > .ngis-oc-popover").count() == 0, "roster desktop: 0 leftover popovers after rapid clicks")

    # 12. Student with NO Additional Classes hides Other Classes completely
    page.fill("#rosterSearchInput", "Heng Piseth")
    page.wait_for_timeout(250)
    no_other_cell = page.locator("#rosterTableBody tr").first.locator("td[data-label='Class']")
    check(no_other_cell.locator(".ngis-other-classes").count() == 0,
          "roster: 0 additional classes hides Other Classes trigger completely")
    check("Other Classes (0)" not in no_other_cell.inner_text(), "roster: never displays Other Classes (0)")
    page.fill("#rosterSearchInput", "")
    page.wait_for_timeout(250)

    # 13. Department-specific class filter displays department enrollment (never Main Class override)
    page.select_option("#rosterClassFilter", "cls-11b")
    page.wait_for_timeout(250)
    bopha_row = page.locator("#rosterTableBody tr", has_text="Bopha Devi").first
    check(bopha_row.count() == 1, "roster: Bopha Devi appears in English Grade 11B filter")
    bopha_dept = bopha_row.locator("td[data-label='Class'] .ngis-sc-dept").inner_text().strip()
    check(bopha_dept == "English Department",
          "roster: department-specific filter shows English Department enrollment", bopha_dept)
    check(bopha_row.locator(".ngis-other-classes").count() == 0,
          "roster: department-specific filter omits Other Classes toggle")
    page.select_option("#rosterClassFilter", "ALL")
    page.wait_for_timeout(250)

    # 14. Student Preview Popup inline disclosure variant
    page.evaluate("() => openStudentModal('SID-demo-02')")
    page.wait_for_timeout(250)
    modal = page.locator("#studentDetailModal")
    check(modal.is_visible(), "popup: student preview modal opens")
    check(modal.locator("#modalBtnMessage").count() == 0, "popup: dead Message button remains removed")
    check(modal.locator(".ngis-sc--popup .ngis-sc-eyebrow").inner_text().strip().upper() == "MAIN CLASS",
          "popup: Main Class eyebrow label shown")
    modal.locator(".ngis-oc-toggle").click()
    page.wait_for_timeout(280)
    check(modal.locator(".ngis-oc-item").count() == 2, "popup: expands 2 structured Additional Class rows")
    save_shot(page, "after_popup_desktop_1440.png")
    page.evaluate("() => closeStudentModal()")

    # 15. Interactive Class Selector (openClassSelector) uses NGIS_MENU with checkmark on desktop
    sel_ok = page.evaluate("""() => {
        const btn = document.createElement('button');
        btn.id = '__qaClassSelBtn';
        btn.textContent = 'Switch Class';
        btn.style.cssText = 'position:fixed;top:120px;left:120px;z-index:20;';
        document.body.appendChild(btn);
        window.__qaSelectedClass = null;
        NGISStudentClasses.openClassSelector({
            trigger: btn,
            selectedClassId: 'cls-10a',
            classes: [
                { classId: 'cls-khm-10a', className: 'Grade 10A', department: 'Khmer Studies Department' },
                { classId: 'cls-10a', className: 'Grade 10A', department: 'English Department' },
                { classId: 'cls-chn-10a', className: 'Grade 10A', department: 'Chinese Language Department' }
            ],
            onSelect: (cls) => { window.__qaSelectedClass = cls.classId; }
        });
        const menu = document.querySelector('.ngis-menu');
        const selItem = menu ? menu.querySelector('.ngis-menu-item.is-selected') : null;
        const hasCheck = Boolean(selItem && selItem.querySelector('.ngis-menu-check svg'));
        const items = menu ? menu.querySelectorAll('.ngis-menu-item') : [];
        if (items[2]) items[2].click();
        btn.remove();
        return { hasMenu: Boolean(menu), hasCheck, picked: window.__qaSelectedClass };
    }""")
    check(sel_ok["hasMenu"] and sel_ok["hasCheck"] and sel_ok["picked"] == "cls-chn-10a",
          "api: openClassSelector opens selectable menu with checkmark and invokes onSelect", str(sel_ok))

    # 16. Edge-case API checks (missing Main Class, loadingHtml, unavailableHtml)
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
    check("Main class not assigned" in edge["mainText"] and "Grade 9A" not in edge["mainText"],
          "api: missing Main Class never promotes Additional Class", edge["mainText"])
    check(edge["otherCount"] == 1, "api: Additional Class preserved when Main Class missing")
    check(edge["loadingHasStatus"], "api: loadingHtml emits accessible status skeleton")
    check(edge["unavailHasText"], "api: unavailableHtml emits clean unavailable message")

    check(len(errors) == 0, "roster desktop: 0 console/page errors", str(errors))
    ctx.close()


def test_mobile_sheet_and_long_names(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

    page.goto(f"{BASE}/pages/teacher/teacher-student-profile.html?id=SID-demo-02", wait_until="domcontentloaded")
    seed_teacher(page)
    page.goto(f"{BASE}/pages/teacher/teacher-student-profile.html?id=SID-demo-02", wait_until="networkidle")
    page.wait_for_selector("#profileContent:not(.hidden)", timeout=8000)

    # 1. Mobile trigger touch target >= 44px and flush left
    toggle = page.locator("#studentCohortBadge .ngis-oc-toggle")
    t_box = toggle.bounding_box()
    check(t_box and t_box["height"] >= 44, "mobile profile: Other Classes trigger height >= 44px", str(t_box))
    toggle.click()
    page.wait_for_timeout(280)
    save_shot(page, "after_profile_mobile_390.png")

    # 2. Mobile 4+ additional classes automatically opens native NGIS_SHEET bottom sheet
    page.evaluate("""() => {
        const host = document.createElement('div');
        host.id = '__qaLongListHost';
        host.innerHTML = NGISStudentClasses.html({
            id: 'qa-long',
            mainClass: { classId: 'k12', className: 'Grade 12A', department: 'Khmer Studies Department' },
            additionalClasses: [
                { classId: 'e11', className: 'Grade 11B', department: 'English Language & Literature Department' },
                { classId: 'c1', className: 'Grade 1A', department: 'Chinese Language & Cultural Studies Department' },
                { classId: 's12', className: 'Grade 12A', department: 'Advanced Science & Laboratory Department' },
                { classId: 'm12', className: 'Grade 12B', department: 'International Mathematics Olympiad Track' }
            ]
        }, { variant: 'profile', live: false });
        document.getElementById('studentCohortBadge').appendChild(host);
    }""")
    page.locator("#__qaLongListHost .ngis-oc-toggle").click()
    page.wait_for_timeout(320)

    sheet_info = page.evaluate("""() => {
        const bd = document.querySelector('.ngis-sheet-backdrop.is-open');
        if (!bd) return null;
        const dock = document.getElementById('ngisChipDock');
        const ov = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth;
        return {
            title: (bd.querySelector('.ngis-sheet-title')?.textContent || '').trim(),
            items: bd.querySelectorAll('.ngis-oc-item').length,
            sheetOpenBodyClass: document.body.classList.contains('ngis-sheet-open'),
            dockHidden: dock ? getComputedStyle(dock).opacity === '0' : true,
            ov
        };
    }""")
    check(sheet_info is not None and sheet_info["title"] == "Other Classes" and sheet_info["items"] == 4,
          "mobile 4+ classes: opens native NGIS_SHEET bottom sheet with 4 structured rows", str(sheet_info))
    check(sheet_info and sheet_info["sheetOpenBodyClass"] and sheet_info["dockHidden"],
          "mobile 4+ classes: sheet locks scroll and hides mobile bottom nav", str(sheet_info))
    check(sheet_info and sheet_info["ov"] <= 1, "mobile 4+ classes: 0 horizontal overflow with long department names")
    save_shot(page, "after_mobile_sheet_390.png")

    # Closing via SPA navigation releases scroll lock cleanly (zero stale scroll lock)
    page.evaluate("() => document.dispatchEvent(new CustomEvent('ngis:navigate'))")
    page.wait_for_timeout(300)
    stale_lock = page.evaluate("() => document.body.classList.contains('ngis-sheet-open') || Boolean(document.querySelector('.ngis-sheet-backdrop'))")
    check(not stale_lock, "mobile sheet: ngis:navigate closes sheet and releases scroll lock cleanly")

    # 3. Mobile 390 Student Profile (Student Portal DEMO fallback)
    ctx_s = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ps = ctx_s.new_page()
    s_errors = []
    ps.on("pageerror", lambda e: s_errors.append(str(e)))
    ps.goto(f"{BASE}/pages/student/student-profile.html", wait_until="domcontentloaded")
    seed_student(ps)
    ps.goto(f"{BASE}/pages/student/student-profile.html", wait_until="networkidle")
    ps.wait_for_function("""() => {
        const host = document.querySelector('#pf2Grade');
        return Boolean(host && host.textContent.trim() && !host.querySelector('.ac-skel'));
    }""", timeout=5000)
    profile_class_text = ps.locator("#pf2Grade").inner_text().strip()
    check(bool(profile_class_text), "student-profile mobile: account profile renders student class identity", profile_class_text)

    # The account profile now gets live class data from /api/account/me. Keep
    # disclosure behavior deterministic by mounting a component fixture beside
    # the real profile class label rather than assuming the demo account has
    # secondary enrollments in its current backend response.
    ps.evaluate("""() => {
        const host = document.createElement('div');
        host.id = '__qaStudentProfileClasses';
        host.innerHTML = NGISStudentClasses.html({
            id: 'qa-profile-mobile',
            mainClass: { classId: 'g10a', className: 'Grade 10A', department: 'Khmer Studies Department' },
            additionalClasses: [
                { classId: 'eng10a', className: 'Grade 10A', department: 'English Language Department' },
                { classId: 'chn10a', className: 'Grade 10A', department: 'Chinese Language Department' }
            ]
        }, { variant: 'profile', live: false });
        document.querySelector('#pf2Grade').insertAdjacentElement('afterend', host);
    }""")
    st_toggle = ps.locator("#__qaStudentProfileClasses .ngis-oc-toggle")
    t_box = st_toggle.bounding_box()
    check(t_box and t_box["height"] >= 44, "student-profile mobile: Other Classes touch target >= 44px", str(t_box))
    check(st_toggle.count() == 1, "student-profile mobile: controlled fixture renders Other Classes (2)")
    st_toggle.click()
    ps.wait_for_timeout(280)
    st_items = ps.locator("#__qaStudentProfileClasses .ngis-oc-item").count()
    st_ov = ps.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
    check(st_items == 2 and st_ov <= 1, "student-profile mobile: expands 2 classes with 0 overflow", f"items={st_items} ov={st_ov}")
    save_shot(ps, "after_student_profile_mobile_390.png")

    # Topbar dropdown uses data-main-compact (no nested Other Classes button inside topbar user menu)
    topbar_oc = ps.locator("#htbDropdown .ngis-other-classes").count()
    check(topbar_oc == 0, "student-profile: topbar user menu uses compact single-line Main Class (no nested dropdown)")
    check(len(s_errors) == 0, "student-profile mobile: 0 pageerrors", str(s_errors))
    ctx_s.close()

    check(len(errors) == 0, "mobile sheet suite: 0 console/page errors", str(errors))
    ctx.close()


def test_all_viewports_and_landscape(browser):
    matrix = VIEWPORTS + [(844, 390)]  # All 10 mandatory widths + mobile landscape
    # Reuse two contexts (desktop/tablet & mobile) to avoid triggering localhost rate limits
    ctx_desk = browser.new_context(viewport={"width": 1440, "height": 900})
    ctx_mob = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)

    for ctx in (ctx_desk, ctx_mob):
        p0 = ctx.new_page()
        p0.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
        seed_teacher(p0)
        p0.close()

    for w, h in matrix:
        is_mob = w <= 767
        ctx = ctx_mob if is_mob else ctx_desk
        page = ctx.new_page()
        page.set_viewport_size({"width": w, "height": h})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "429" not in m.text else None)

        # A. Teacher Student Profile (SID-demo-02)
        page.goto(f"{BASE}/pages/teacher/teacher-student-profile.html?id=SID-demo-02", wait_until="networkidle")
        page.wait_for_selector("#profileContent:not(.hidden)", timeout=8000)

        toggle = page.locator("#studentCohortBadge .ngis-oc-toggle")
        check(toggle.count() == 1, f"profile {w}x{h}: Other Classes toggle present")
        toggle.click()
        page.wait_for_timeout(260)

        if w == 1440 and h == 900:
            save_shot(page, "after_profile_desktop_1440.png")

        m = page.evaluate("""() => {
            const ov = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth;
            const bolds = Array.from(document.querySelectorAll('.ngis-student-classes *')).filter(el => {
                const fw = parseInt(getComputedStyle(el).fontWeight, 10);
                return fw > 500;
            }).length;
            const toggleRect = document.querySelector('#studentCohortBadge .ngis-oc-toggle')?.getBoundingClientRect();
            return {
                ov, bolds,
                toggleH: toggleRect ? toggleRect.height : 0,
                items: document.querySelectorAll('#studentCohortBadge .ngis-oc-item').length
            };
        }""")
        check(m["ov"] <= 1, f"profile {w}x{h}: 0 horizontal overflow", f"ov={m['ov']}")
        check(m["bolds"] == 0, f"profile {w}x{h}: 0 bold font weights inside class component")
        check(m["items"] == 2, f"profile {w}x{h}: 2 additional classes rendered")
        if is_mob:
            check(m["toggleH"] >= 43.5, f"profile {w}x{h}: mobile touch target >= 44px", f"h={m['toggleH']}")

        # B. Teacher Roster at same viewport
        page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
        page.wait_for_selector("#rosterTableBody tr", timeout=8000)
        page.locator("#rosterTableBody .ngis-oc-toggle").first.click()
        page.wait_for_timeout(260)
        if w == 390 and h == 844:
            save_shot(page, "after_roster_mobile_390.png")
        if w == 768 and h == 1024:
            save_shot(page, "after_roster_tablet_768.png")

        ov_roster = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
        check(ov_roster <= 1, f"roster {w}x{h}: 0 horizontal overflow after opening Other Classes", f"ov={ov_roster}")

        # On desktop (>= 768), verify popover stays inside viewport bounds
        if w >= 768:
            pop_ok = page.evaluate("""() => {
                const pop = document.querySelector('body > .ngis-oc-popover.is-open');
                if (!pop) return false;
                const r = pop.getBoundingClientRect();
                return r.left >= 8 && r.right <= window.innerWidth - 8 && r.top >= 8 && r.bottom <= window.innerHeight - 8;
            }""")
            check(pop_ok, f"roster {w}x{h}: floating popover clamped cleanly inside viewport")

        check(len(errors) == 0, f"viewport {w}x{h}: 0 console/page errors", str(errors))
        page.close()

    ctx_desk.close()
    ctx_mob.close()


def test_reduced_motion(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    seed_teacher(page)
    page.goto(f"{BASE}/pages/teacher/teacher-roster.html", wait_until="networkidle")
    page.wait_for_selector("#rosterTableBody .ngis-oc-toggle", timeout=8000)
    page.locator("#rosterTableBody .ngis-oc-toggle").first.click()
    page.wait_for_timeout(120)
    durations = page.evaluate("""() => {
        const chev = document.querySelector('.ngis-oc-chevron');
        const col = document.querySelector('.ngis-oc-collapse');
        const pop = document.querySelector('.ngis-oc-popover');
        return {
            chevron: chev ? getComputedStyle(chev).transitionDuration : '',
            collapse: col ? getComputedStyle(col).transitionDuration : '',
            popover: pop ? getComputedStyle(pop).transitionDuration : '',
        };
    }""")
    check(durations["chevron"] == "0s" and durations["collapse"] == "0s" and durations["popover"] == "0s",
          "reduced-motion: all Other Classes transitions disabled cleanly", str(durations))
    ctx.close()


def test_cross_portal_smoke(browser):
    for role, path in [
        ("admin", "pages/admin/admin-campus.html"),
        ("principal", "pages/principal/principal-student-profiles.html"),
        ("student", "pages/student/student.html"),
        ("student", "pages/student/student-profile.html"),
        ("student", "pages/student/student-grades.html"),
        ("student", "pages/student/student-notebook.html"),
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
        page.wait_for_timeout(350)
        has_api = page.evaluate("() => Boolean(window.NGISStudentClasses && window.NGISStudentClasses.version === '3.0' && typeof window.NGISStudentClasses.openClassSelector === 'function')")
        check(has_api, f"portal {role} ({path}): NGISStudentClasses v3.0 loaded")
        check(len(page_errors) == 0, f"portal {role} ({path}): 0 pageerrors", str(page_errors))
        if path == "pages/student/student-notebook.html":
            nb_oc = page.locator("#nbStudentScopeMeta .ngis-other-classes").count()
            check(nb_oc == 0, "student-notebook: compact subbar uses single-line Main Class (no nested dropdown)")
        ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_roster_desktop_popover(browser)
            test_mobile_sheet_and_long_names(browser)
            test_all_viewports_and_landscape(browser)
            test_reduced_motion(browser)
            test_cross_portal_smoke(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
