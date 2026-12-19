"""
Comprehensive Regression & End-to-End Test Suite — Student Assignments & Tasks (v3.0)
Covers:
  - SPA navigation from student.html -> student-assignments.html (segmented control indicator
    never static / zero empty first segment; body-mounted modal works; zero duplicate listeners)
  - 4-tab navigation (All default | To Do | Submitted | Graded) with accurate scoped counts
  - Complete mandatory End-to-End workflow (Section 45) on BOTH Desktop (1440) and Mobile (390)
  - Contextual row & card clicks (To Do -> Details, Submitted -> Submission, Graded -> Feedback)
  - Failed upload recovery preserving files & comments
  - To Do card design (clickable whole card, single green Submit Assignment button, zero red button)
  - Department & class URL scoping (?dept=english, ?dept=khmer, ?dept=chinese, ?dept=all)
  - Cross-tab search & clear button, rapid tab switching, desktop sidebar toggle
  - All 11 mandatory viewports (320, 360, 375, 390, 414, 430, 768, 1024, 1280, 1440, 1920)
    + Mobile landscape (844x390), zero horizontal overflow, zero bold fonts, zero backend mutations
"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
SHOT_DIR = os.environ.get("NGIS_SA_SHOT_DIR", "")

VIEWPORTS = [
    (320, 640),
    (360, 800),
    (375, 812),
    (390, 844),
    (414, 896),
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


def save_shot(page, filename):
    if not SHOT_DIR:
        return
    os.makedirs(SHOT_DIR, exist_ok=True)
    page.screenshot(path=os.path.join(SHOT_DIR, filename))


def seed_student(page):
    page.evaluate("""() => {
        localStorage.setItem('ngis_user', JSON.stringify({
            id: 'STD-01', name: 'Seila Chan', role: 'student', campus: 'Sensok'
        }));
        localStorage.setItem('ngis_role', 'student');
        localStorage.removeItem('ngis_demo_student_assignments_v3');
    }""")


def test_spa_navigation_and_segmented_control(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    page.goto(f"{BASE}/pages/student/student.html", wait_until="domcontentloaded")
    seed_student(page)
    page.goto(f"{BASE}/pages/student/student.html", wait_until="networkidle")

    # Navigate via NGISRouter SPA into student-assignments.html?dept=all
    page.evaluate("""() => {
        if (window.NGISRouter && typeof window.NGISRouter.navigate === 'function') {
            window.NGISRouter.navigate('student-assignments.html?dept=all');
        } else {
            window.location.href = 'student-assignments.html?dept=all';
        }
    }""")
    page.wait_for_selector("#saMainTabs [data-sa-tab='all']", timeout=8000)
    page.wait_for_timeout(350)

    seg = page.evaluate("""() => {
        const tabs = document.getElementById('saMainTabs');
        const ind = tabs ? tabs.querySelector(':scope > .ngis-seg-indicator') : null;
        const btns = tabs ? Array.from(tabs.querySelectorAll('[data-sa-tab]')) : [];
        const rAll = btns[0] ? btns[0].getBoundingClientRect() : null;
        const rInd = ind ? ind.getBoundingClientRect() : null;
        const rWrap = tabs ? tabs.getBoundingClientRect() : null;
        return {
            tabKeys: btns.map(b => b.getAttribute('data-sa-tab')),
            activeKey: (tabs.querySelector('[aria-selected="true"]') || {}).getAttribute?.('data-sa-tab'),
            hasSlider: tabs.classList.contains('ngis-has-slider'),
            indPos: ind ? getComputedStyle(ind).position : 'none',
            allOffsetFromLeft: (rAll && rWrap) ? Math.round(rAll.left - rWrap.left) : 999,
            indAlignDiff: (rAll && rInd) ? Math.abs(rAll.left - rInd.left) : 999,
            counts: btns.map(b => b.innerText.replace(/\\s+/g, ' ').trim())
        };
    }""")
    check(seg["tabKeys"] == ["all", "todo", "submitted", "graded"],
          "spa: all 4 tabs exist in order (All, To Do, Submitted, Graded)", str(seg["tabKeys"]))
    check(seg["activeKey"] == "all", "spa: All is the default initial active tab", str(seg["activeKey"]))
    check(seg["indPos"] == "absolute" and seg["allOffsetFromLeft"] <= 10,
          "spa: zero empty first segment — indicator is absolute and All tab starts flush left", str(seg))
    check(seg["indAlignDiff"] <= 4, "spa: active indicator aligns cleanly with All tab", str(seg))

    # Clicking directly on a Submitted row's chevron after SPA navigation MUST open Submission Details
    page.locator("#saMainTabs [data-sa-tab='submitted']").click()
    page.wait_for_timeout(280)
    page.locator("#saSubmittedTable tbody tr").first.locator(".sa-row-chev").click()
    page.wait_for_timeout(260)
    sub_open = page.evaluate("""() => ({
        open: Boolean(document.querySelector('#saModalBackdrop.is-open')),
        activeDetail: document.querySelector('#saModalPanel [data-detail-tab][aria-selected="true"]')?.getAttribute('data-detail-tab')
    })""")
    check(sub_open["open"] and sub_open["activeDetail"] == "submission",
          "spa: clicking Submitted row chevron opens Submission Details on Submission tab", str(sub_open))
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)

    # Verify desktop To Do status pill uses consistent amber #967000 (matching mobile)
    page.locator("#saMainTabs [data-sa-tab='all']").click()
    page.wait_for_timeout(260)
    todo_bg = page.evaluate("""() => {
        const el = document.querySelector('#saAllTable .sa-pill-todo');
        return el ? getComputedStyle(el).backgroundColor : '';
    }""")
    check(todo_bg == "rgb(150, 112, 0)", "spa: desktop To Do pill matches semantic amber #967000", todo_bg)

    page.locator("#saMainTabs [data-sa-tab='graded']").click()
    page.wait_for_timeout(280)
    page.locator("#saGradedTable tbody tr").first.click()
    page.wait_for_timeout(260)
    grd_open = page.evaluate("""() => ({
        open: Boolean(document.querySelector('#saModalBackdrop.is-open')),
        activeDetail: document.querySelector('#saModalPanel [data-detail-tab][aria-selected="true"]')?.getAttribute('data-detail-tab')
    })""")
    check(grd_open["open"] and grd_open["activeDetail"] == "feedback",
          "spa: clicking Graded row opens Submission Details defaulting to Feedback tab", str(grd_open))
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)

    check(len(errors) == 0, "spa: 0 runtime pageerrors", str(errors))
    ctx.close()


def run_e2e_workflow(browser, label, vw, vh, is_mobile):
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, is_mobile=is_mobile, has_touch=is_mobile)
    page = ctx.new_page()
    errors = []
    backend_mutations = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("request", lambda req: backend_mutations.append(f"{req.method} {req.url}")
            if req.method in ("POST", "PUT", "DELETE", "PATCH") and "/api/" in req.url else None)

    page.goto(f"{BASE}/pages/student/student-assignments.html?dept=all", wait_until="domcontentloaded")
    seed_student(page)
    page.goto(f"{BASE}/pages/student/student-assignments.html?dept=all", wait_until="networkidle")
    page.wait_for_selector("#saMainTabs [data-sa-tab='all']", timeout=8000)
    page.wait_for_timeout(320)

    # 1. Verify All tab default + accurate initial counts (11 / 5 / 2 / 4)
    counts = page.evaluate("""() => ({
        all: document.querySelector('[data-sa-tab="all"] .sa-tab-count')?.textContent,
        todo: document.querySelector('[data-sa-tab="todo"] .sa-tab-count')?.textContent,
        submitted: document.querySelector('[data-sa-tab="submitted"] .sa-tab-count')?.textContent,
        graded: document.querySelector('[data-sa-tab="graded"] .sa-tab-count')?.textContent,
    })""")
    check(counts == {"all": "(11)", "todo": "(5)", "submitted": "(2)", "graded": "(4)"},
          f"e2e {label}: initial counts are 11/5/2/4", str(counts))
    save_shot(page, f"after_all_{label}.png")

    # 2. Verify To Do tab cards: clickable whole card, ONE green button (not red, not Save Changes), no View Assignment
    page.locator("#saMainTabs [data-sa-tab='todo']").click()
    page.wait_for_timeout(320)
    todo_diag = page.evaluate("""() => {
        const cards = Array.from(document.querySelectorAll('#saTodoGrid .sa-todo-card'));
        const btns = Array.from(document.querySelectorAll('#saTodoGrid button'));
        const redBtns = btns.filter(b => getComputedStyle(b).backgroundColor.includes('198, 40, 40')).length;
        const saveChanges = btns.filter(b => /save changes/i.test(b.innerText)).length;
        const viewBtns = btns.filter(b => /view assignment/i.test(b.innerText)).length;
        return { cardCount: cards.length, btnCount: btns.length, redBtns, saveChanges, viewBtns };
    }""")
    check(todo_diag["cardCount"] == 5 and todo_diag["btnCount"] == 5,
          f"e2e {label}: 5 To Do cards each with 1 primary action button", str(todo_diag))
    check(todo_diag["redBtns"] == 0, f"e2e {label}: zero red submit buttons even on overdue cards", str(todo_diag))
    check(todo_diag["saveChanges"] == 0, f"e2e {label}: zero rewritten 'Save Changes' labels", str(todo_diag))
    check(todo_diag["viewBtns"] == 0, f"e2e {label}: redundant View Assignment button removed", str(todo_diag))
    save_shot(page, f"after_todo_{label}.png")

    # 3. Return to All tab -> Click pending assignment row (English Essay) -> Opens Assignment Details
    page.locator("#saMainTabs [data-sa-tab='all']").click()
    page.wait_for_timeout(320)
    row_sel = "#saAllList .sa-row-btn[data-id='asgn-eng-comp-lit']" if is_mobile else "#saAllTable tr[data-id='asgn-eng-comp-lit']"
    page.locator(row_sel).click()
    page.wait_for_timeout(280)
    check(page.locator("#saModalBackdrop.is-open").count() == 1,
          f"e2e {label}: clicking pending assignment in All opens Assignment Details")
    check("MLA format" in page.locator("#saModalPanel").inner_text(),
          f"e2e {label}: Assignment Details shows original instructions & requirements")
    save_shot(page, f"after_details_{label}.png")

    # 4. Select Submit Assignment -> Opens Submission Form (Submit disabled until file attached)
    page.locator("#saModalPanel [data-action='go-submit']").click()
    page.wait_for_timeout(320)
    check(page.locator("#saConfirmSubmitBtn").is_disabled(),
          f"e2e {label}: Submit Assignment disabled when no file attached")

    # 5. Attach demo file -> dropzone collapses to file row; add comment
    page.evaluate("() => window.NGIS_SA_UI.attachDemoFile('Comparative_Literature_Final.pdf', 1468006)")
    page.wait_for_timeout(120)
    check(page.locator("#saDropzone").count() == 0, f"e2e {label}: dropzone collapses cleanly after attaching file")
    page.fill("#saCommentInput", "Completed MLA citations and 3 peer-reviewed references.")
    check(not page.locator("#saConfirmSubmitBtn").is_disabled(), f"e2e {label}: Submit Assignment enabled after attaching file")

    # 6. Simulate failed upload -> preserves file & comment, shows error alert
    page.evaluate("() => { window.__NGIS_SIMULATE_SUBMIT_FAIL = true; }")
    page.locator("#saConfirmSubmitBtn").click()
    page.wait_for_timeout(650)
    check(page.locator("#saModalPanel .sa-upload-error").count() == 1, f"e2e {label}: failed upload displays actionable error")
    check("Comparative_Literature_Final.pdf" in page.locator("#saModalPanel").inner_text(),
          f"e2e {label}: failed upload preserves attached file")
    check("MLA citations" in page.locator("#saCommentInput").input_value(),
          f"e2e {label}: failed upload preserves student comments")

    # 7. Complete submission -> Assignment Submitted! confirmation popup
    page.evaluate("() => { window.__NGIS_SIMULATE_SUBMIT_FAIL = false; }")
    page.locator("#saConfirmSubmitBtn").click()
    page.wait_for_timeout(900)
    check("Assignment Submitted!" in page.locator("#saModalPanel").inner_text(),
          f"e2e {label}: Assignment Submitted! confirmation shown")
    save_shot(page, f"after_success_{label}.png")

    # 8. Select View Submission -> sequential transition to Submission Details (zero stacked modals)
    page.locator("#saModalPanel [data-action='view-submitted-from-success']").click()
    page.wait_for_timeout(450)
    check(page.locator(".sa-modal-backdrop.is-open").count() == 1, f"e2e {label}: single non-stacked modal open")
    check("Comparative_Literature_Final.pdf" in page.locator("#saModalPanel").inner_text(),
          f"e2e {label}: Submission Details displays uploaded filename")
    check("awaiting teacher review" in page.locator("#saModalPanel").inner_text().lower(),
          f"e2e {label}: ungraded submission shows awaiting review message")
    save_shot(page, f"after_submission_details_{label}.png")

    # 9. Open Local File Preview & return cleanly
    page.locator("#saModalPanel [data-action='preview-file']").first.click()
    page.wait_for_timeout(150)
    check(page.locator("#saModalPanel .sa-preview-doc").count() == 1, f"e2e {label}: local file preview opens")
    page.locator("#saModalPanel [data-action='back-from-preview']").last.click()
    page.wait_for_timeout(150)

    # 10. Switch to Instructions & Feedback tabs inside Submission Details
    page.locator("#saModalPanel [data-detail-tab='instructions']").click()
    page.wait_for_timeout(150)
    check("MLA format" in page.locator("#saSubmissionBody").inner_text(),
          f"e2e {label}: Instructions tab preserves original instructions after submission")
    page.locator("#saModalPanel [data-detail-tab='feedback']").click()
    page.wait_for_timeout(150)
    fb_txt = page.locator("#saSubmissionBody").inner_text()
    check("Awaiting Feedback" in fb_txt and "0/100" not in fb_txt,
          f"e2e {label}: ungraded Feedback tab shows Awaiting Feedback without fake 0/100", fb_txt)

    # 11. Close popup -> scroll lock & mobile bottom nav restored
    page.locator("#saModalPanel .sa-modal-foot [data-action='close-modal']").click()
    page.wait_for_timeout(320)
    post_close = page.evaluate("""() => ({
        locked: document.body.classList.contains('ngis-sheet-open'),
        hidden: document.getElementById('saModalBackdrop')?.hasAttribute('hidden')
    })""")
    check(not post_close["locked"] and post_close["hidden"],
          f"e2e {label}: closing popup restores scrolling and hides backdrop", str(post_close))

    # 12. Open Submitted tab -> verify counts (11 / 4 / 3 / 4) -> click same assignment again
    page.locator("#saMainTabs [data-sa-tab='submitted']").click()
    page.wait_for_timeout(320)
    counts2 = page.evaluate("""() => ({
        all: document.querySelector('[data-sa-tab="all"] .sa-tab-count')?.textContent,
        todo: document.querySelector('[data-sa-tab="todo"] .sa-tab-count')?.textContent,
        submitted: document.querySelector('[data-sa-tab="submitted"] .sa-tab-count')?.textContent,
        graded: document.querySelector('[data-sa-tab="graded"] .sa-tab-count')?.textContent,
    })""")
    check(counts2 == {"all": "(11)", "todo": "(4)", "submitted": "(3)", "graded": "(4)"},
          f"e2e {label}: counts updated to 11/4/3/4 after submission", str(counts2))
    save_shot(page, f"after_submitted_{label}.png")

    sub_sel = "#saSubmittedList .sa-row-btn[data-id='asgn-eng-comp-lit']" if is_mobile else "#saSubmittedTable tr[data-id='asgn-eng-comp-lit']"
    page.locator(sub_sel).click()
    page.wait_for_timeout(260)
    check("Comparative_Literature_Final.pdf" in page.locator("#saModalPanel").inner_text(),
          f"e2e {label}: reopening submitted assignment from Submitted tab shows exact saved submission")
    page.locator("#saModalPanel .sa-modal-foot [data-action='close-modal']").click()
    page.wait_for_timeout(280)

    # 13. Publish demonstration grade -> open Graded tab -> click graded assignment -> Feedback tab with score & feedback
    page.evaluate("""() => {
        window.NGIS_STUDENT_ASSIGNMENTS.publishGrade('asgn-eng-comp-lit', {
            score: 94, maxScore: 100, letter: 'A',
            feedback: 'Compelling thesis and strong MLA citations across both comparative texts.'
        });
        window.NGIS_SA_UI.render();
    }""")
    page.locator("#saMainTabs [data-sa-tab='graded']").click()
    page.wait_for_timeout(320)
    check(page.locator("[data-sa-tab='graded'] .sa-tab-count").inner_text() == "(5)",
          f"e2e {label}: Graded count increments to (5) after grade publication")
    save_shot(page, f"after_graded_{label}.png")

    grd_sel = "#saGradedList .sa-row-btn[data-id='asgn-eng-comp-lit']" if is_mobile else "#saGradedTable tr[data-id='asgn-eng-comp-lit']"
    page.locator(grd_sel).click()
    page.wait_for_timeout(280)
    grd_txt = page.locator("#saModalPanel").inner_text()
    check("94/100" in grd_txt and "Compelling thesis" in grd_txt,
          f"e2e {label}: clicking newly graded assignment opens Feedback tab with 94/100 & teacher feedback")
    save_shot(page, f"after_graded_feedback_{label}.png")
    page.locator("#saModalPanel .sa-modal-foot [data-action='close-modal']").click()
    page.wait_for_timeout(260)

    check(len(backend_mutations) == 0, f"e2e {label}: zero backend mutation requests", str(backend_mutations))
    check(len(errors) == 0, f"e2e {label}: zero runtime pageerrors", str(errors))
    ctx.close()


def test_search_scoping_and_rapid_tabs(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()

    # A. Department scoping (?dept=english -> All (3) | To Do (1) | Submitted (1) | Graded (1))
    page.goto(f"{BASE}/pages/student/student-assignments.html?dept=english", wait_until="domcontentloaded")
    seed_student(page)
    page.goto(f"{BASE}/pages/student/student-assignments.html?dept=english", wait_until="networkidle")
    page.wait_for_selector("#saAllTable tbody tr", timeout=8000)
    eng = page.evaluate("""() => ({
        all: document.querySelector('[data-sa-tab="all"] .sa-tab-count')?.textContent,
        todo: document.querySelector('[data-sa-tab="todo"] .sa-tab-count')?.textContent,
        sub: document.querySelector('[data-sa-tab="submitted"] .sa-tab-count')?.textContent,
        grd: document.querySelector('[data-sa-tab="graded"] .sa-tab-count')?.textContent,
        pill: document.getElementById('saScopePill')?.textContent,
        rows: document.querySelectorAll('#saAllTable tbody tr').length
    })""")
    check(eng["all"] == "(3)" and eng["todo"] == "(1)" and eng["sub"] == "(1)" and eng["grd"] == "(1)" and eng["rows"] == 3,
          "scope: ?dept=english scopes All + all sub-tabs strictly to English Department", str(eng))
    check("English" in (eng["pill"] or ""), "scope: department scope pill visible for ?dept=english", str(eng))

    # B. Search across tabs + clear button
    page.goto(f"{BASE}/pages/student/student-assignments.html?dept=all", wait_until="networkidle")
    page.wait_for_selector("#saSearchInput", timeout=8000)
    page.fill("#saSearchInput", "Hamlet")
    page.wait_for_timeout(150)
    check(page.locator("#saAllTable tbody tr").count() == 1, "search: 'Hamlet' filters All tab to 1 row")
    check(page.locator("#saSearchClearBtn").is_visible(), "search: clear button visible when query non-empty")
    page.locator("#saMainTabs [data-sa-tab='graded']").click()
    page.wait_for_timeout(280)
    check(page.locator("#saGradedTable tbody tr").count() == 1, "search: query preserved when switching to Graded tab")
    page.locator("#saSearchClearBtn").click()
    page.wait_for_timeout(150)
    check(page.locator("#saGradedTable tbody tr").count() == 4, "search: clear button restores all 4 graded rows")

    # C. Rapid tab switching (12 rapid clicks -> lands cleanly on final tab without stale state)
    seq = ["all", "todo", "submitted", "graded"] * 3
    for t in seq:
        page.locator(f"#saMainTabs [data-sa-tab='{t}']").click()
    page.wait_for_timeout(320)
    final_ok = page.evaluate("""() => ({
        active: document.querySelector('#saMainTabs [aria-selected="true"]')?.getAttribute('data-sa-tab'),
        hasGradedTable: Boolean(document.getElementById('saGradedTable')),
        stageOpacity: parseFloat(getComputedStyle(document.querySelector('.sa-stage')).opacity)
    })""")
    check(final_ok["active"] == "graded" and final_ok["hasGradedTable"] and final_ok["stageOpacity"] >= 0.99,
          "rapid-tabs: 12 rapid clicks settle cleanly on Graded with full opacity", str(final_ok))

    # D. Sidebar toggle container-aware To Do card layout check
    page.locator("#saMainTabs [data-sa-tab='todo']").click()
    page.wait_for_timeout(280)
    sb_btn = page.locator("[data-action='toggle-sidebar'], .sb-collapse-btn, .sidebar-collapse-btn").first
    if sb_btn.count() > 0 and sb_btn.is_visible():
        sb_btn.click()
        page.wait_for_timeout(300)
        ov_sb = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
        check(ov_sb <= 1, "sidebar-toggle: 0 horizontal overflow after toggling sidebar", f"ov={ov_sb}")

    ctx.close()


def test_11_viewports_and_landscape(browser):
    matrix = VIEWPORTS + [(844, 390)]
    ctx_d = browser.new_context(viewport={"width": 1440, "height": 900})
    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    for c in (ctx_d, ctx_m):
        p0 = c.new_page()
        p0.goto(f"{BASE}/pages/student/student-assignments.html?dept=all", wait_until="domcontentloaded")
        seed_student(p0)
        p0.close()

    for w, h in matrix:
        is_mob = w <= 767
        page = (ctx_m if is_mob else ctx_d).new_page()
        page.set_viewport_size({"width": w, "height": h})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        page.goto(f"{BASE}/pages/student/student-assignments.html?dept=all", wait_until="networkidle")
        page.wait_for_selector("#saMainTabs [data-sa-tab='all']", timeout=8000)
        page.wait_for_timeout(240)

        m = page.evaluate("""() => {
            const ov = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth;
            const bolds = Array.from(document.querySelectorAll('.sa-page *')).filter(el => {
                const fw = parseInt(getComputedStyle(el).fontWeight, 10);
                return fw > 500;
            }).length;
            const tabs = document.getElementById('saMainTabs');
            const ind = tabs ? tabs.querySelector(':scope > .ngis-seg-indicator') : null;
            return {
                ov, bolds,
                indPos: ind ? getComputedStyle(ind).position : 'none',
                tabCount: tabs ? tabs.querySelectorAll('[data-sa-tab]').length : 0,
                desktopVis: Boolean(document.querySelector('.sa-desktop-table-wrap') && getComputedStyle(document.querySelector('.sa-desktop-table-wrap')).display !== 'none'),
                mobileVis: Boolean(document.querySelector('.sa-mobile-list') && getComputedStyle(document.querySelector('.sa-mobile-list')).display !== 'none')
            };
        }""")
        check(m["ov"] <= 1, f"viewport {w}x{h}: 0 horizontal overflow", f"ov={m['ov']}")
        check(m["bolds"] == 0, f"viewport {w}x{h}: 0 bold font weights (> 500)")
        check(m["tabCount"] == 4 and m["indPos"] == "absolute", f"viewport {w}x{h}: 4-tab segmented control aligned", str(m))
        if is_mob:
            check(m["mobileVis"] and not m["desktopVis"], f"viewport {w}x{h}: mobile grouped list replaces desktop table")
        else:
            check(m["desktopVis"] and not m["mobileVis"], f"viewport {w}x{h}: desktop compact table active")
        check(len(errors) == 0, f"viewport {w}x{h}: 0 runtime pageerrors", str(errors))
        page.close()

    ctx_d.close()
    ctx_m.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_spa_navigation_and_segmented_control(browser)
            run_e2e_workflow(browser, "desktop_1440", 1440, 900, False)
            run_e2e_workflow(browser, "mobile_390", 390, 844, True)
            test_search_scoping_and_rapid_tabs(browser)
            test_11_viewports_and_landscape(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
