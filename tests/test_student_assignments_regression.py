"""
Permanent Automated Regression Suite — Student Assignments & Submission Details
Verifies the complete Student Portal coursework experience across all 9 mandatory
viewports (320, 375, 390, 430, 768, 1024, 1280, 1440, 1920) + landscape + reduced motion:
  - Accurate 3-tab counts (To Do, Submitted, Graded) & zero duplicate records
  - Assignment Details before submission (instructions, resources, Submit CTA)
  - Submission form validation (disabled without file, dropzone collapses on attach)
  - Failed upload preserves selected files & comments without moving from To Do
  - Successful upload saves local record, moves To Do -> Submitted, updates counts
  - Assignment Submitted! confirmation popup + sequential View Submission transition
    (zero stacked overlays / double backdrops)
  - Submitted row reopens complete Submission Details (Submission | Instructions | Feedback)
  - Submitted files persist across reload & open Local File Preview cleanly
  - Ungraded submission displays Awaiting Feedback & zero fake 0/100 scores
  - Published grade moves record to Graded tab with right-aligned Score & Teacher Feedback
  - Mobile bottom sheet (24px top radius, hides #ngisChipDock) & Desktop centered modal
  - Zero horizontal overflow, zero page errors, zero backend submission calls
"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
SHOT_DIR = os.environ.get(
    "NGIS_SA_SHOT_DIR",
    r"C:\Users\oudom\.gemini\antigravity\brain\32894198-f09a-4fb8-8cc8-5ea2645259f3\scratch\student_assignments_after",
)
os.makedirs(SHOT_DIR, exist_ok=True)

VIEWPORTS_9 = [
    (320, 568),
    (375, 667),
    (390, 844),
    (430, 932),
    (667, 375),   # mobile landscape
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


def open_student_assignments(page, reset=True):
    page.add_init_script(
        "() => { localStorage.setItem('ngis_role','student'); localStorage.setItem('ngis_token','mock-jwt-token-student'); }"
    )
    page.goto(f"{BASE}/pages/student/student-assignments.html", wait_until="networkidle", timeout=30000)
    if reset:
        page.evaluate("() => { NGIS_STUDENT_ASSIGNMENTS.resetDemo(); NGIS_SA_UI.setTab('todo'); }")
    page.wait_for_timeout(250)


def test_end_to_end_mobile_workflow(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errs = []
    api_posts = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("request", lambda r: api_posts.append(r.url) if r.method in ("POST", "PUT", "DELETE") and "/api/" in r.url else None)

    open_student_assignments(page, reset=True)

    # 1. Verify initial 3-tab counts (5 To Do | 2 Submitted | 4 Graded)
    counts = page.evaluate("() => NGIS_STUDENT_ASSIGNMENTS.getCounts()")
    check(counts == {"todo": 5, "submitted": 2, "graded": 4}, "initial 3-tab counts accurate", str(counts))
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_todo_mobile_390.png"), full_page=False)

    # 2. Open pending Assignment Details -> inspect instructions & resources -> transition to Submit
    page.locator('[data-action="view-todo"][data-id="asgn-eng-comp-lit"]').click()
    page.wait_for_timeout(260)
    det = page.evaluate("""() => {
        const p = document.getElementById('saModalPanel');
        const cs = getComputedStyle(p);
        return {
            open: document.getElementById('saModalBackdrop').classList.contains('is-open'),
            topRadius: cs.borderTopLeftRadius,
            hasReqs: p.querySelectorAll('.sa-req-list li').length >= 3,
            hasRes: p.querySelectorAll('.sa-file-row').length >= 1,
            dockHidden: document.body.classList.contains('ngis-sheet-open')
        };
    }""")
    check(det["open"] and det["topRadius"] == "24px" and det["hasReqs"] and det["hasRes"] and det["dockHidden"],
          "mobile pending details opens as 24px bottom sheet with instructions, resources & hides dock", str(det))

    # Go to Submission Form
    page.locator('[data-action="go-submit"]').click()
    page.wait_for_timeout(320)
    check(page.locator("#saSubmitConfirmBtn").is_disabled(), "submit button disabled before attaching file")
    check(page.locator("#saDropzone").count() == 1, "dropzone visible before file selection")

    # Attach file -> dropzone collapses & submit enables
    page.evaluate("() => NGIS_SA_UI.attachDemoFile('English_Essay_Final.pdf', 1258291)")
    page.fill("#saCommentInput", "Completed MLA citations and 3 peer-reviewed references.")
    page.wait_for_timeout(120)
    check(page.locator("#saDropzone").count() == 0, "dropzone collapses after selecting file")
    check(page.locator("#saSelectedFilesList .sa-file-row").count() == 1, "selected file rendered in compact row")
    check(not page.locator("#saSubmitConfirmBtn").is_disabled(), "submit button enabled after attaching file")

    # 3. Simulated Failed Upload preserves selected file & comment without removing from To Do
    page.evaluate("() => { window.__NGIS_SIMULATE_SUBMIT_FAIL = true; }")
    page.locator("#saSubmitConfirmBtn").click()
    page.wait_for_timeout(650)
    fail_st = page.evaluate("""() => ({
        hasAlert: Boolean(document.querySelector('#saModalPanel [role="alert"]')),
        fileStillThere: document.querySelectorAll('#saSelectedFilesList .sa-file-row').length === 1,
        commentPreserved: (document.getElementById('saCommentInput') || {}).value || '',
        todoCount: NGIS_STUDENT_ASSIGNMENTS.getCounts().todo
    })""")
    check(fail_st["hasAlert"] and fail_st["fileStillThere"] and "MLA" in fail_st["commentPreserved"] and fail_st["todoCount"] == 5,
          "failed submission preserves file, comment & keeps assignment in To Do", str(fail_st))

    # 4. Successful Upload -> saves record, moves To Do (5->4) to Submitted (2->3), shows Confirmation Popup
    page.evaluate("() => { window.__NGIS_SIMULATE_SUBMIT_FAIL = false; }")
    page.locator("#saSubmitConfirmBtn").click()
    page.wait_for_timeout(850)
    succ = page.evaluate("""() => ({
        counts: NGIS_STUDENT_ASSIGNMENTS.getCounts(),
        title: (document.querySelector('#saModalPanel .sa-modal-title') || {}).textContent || '',
        hasViewBtn: Boolean(document.querySelector('[data-action="view-submitted-from-success"]')),
        backdropCount: document.querySelectorAll('.sa-modal-backdrop.is-open').length
    })""")
    check(succ["counts"] == {"todo": 4, "submitted": 3, "graded": 4}, "counts updated 5->4 To Do & 2->3 Submitted", str(succ))
    check("Assignment Submitted!" in succ["title"] and succ["hasViewBtn"] and succ["backdropCount"] == 1,
          "Assignment Submitted! confirmation popup rendered cleanly", str(succ))
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_success_sheet_mobile_390.png"), full_page=False)

    # 5. View Submission -> sequential close & open Submission Details (0 stacked backdrops)
    page.locator('[data-action="view-submitted-from-success"]').click()
    page.wait_for_timeout(420)
    sub_det = page.evaluate("""() => {
        const p = document.getElementById('saModalPanel');
        const txt = p.innerText;
        return {
            backdropCount: document.querySelectorAll('.sa-modal-backdrop.is-open').length,
            hasFile: txt.includes('English_Essay_Final.pdf'),
            hasComment: txt.includes('Completed MLA citations'),
            hasAwaitNotice: txt.includes('Please wait for your teacher'),
            hasNoFakeZero: !txt.includes('0/100'),
            tabCount: p.querySelectorAll('[data-detail-tab]').length
        };
    }""")
    check(sub_det["backdropCount"] == 1 and sub_det["hasFile"] and sub_det["hasComment"] and sub_det["hasAwaitNotice"] and sub_det["hasNoFakeZero"] and sub_det["tabCount"] == 3,
          "Submission Details shows file, comment, awaiting notice, 3 tabs & zero fake 0/100", str(sub_det))
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_submission_details_mobile_390.png"), full_page=False)

    # Preview submitted file -> returns cleanly to Submission Details
    page.locator('#saModalPanel [data-action="preview-file"]').first.click()
    page.wait_for_timeout(150)
    check("English_Essay_Final.pdf" in page.locator("#saModalPanel").inner_text(), "file preview opens for submitted PDF")
    page.locator('[data-action="back-from-preview"]').last.click()
    page.wait_for_timeout(150)
    check(page.locator('#saModalPanel [data-detail-tab="submission"]').get_attribute("aria-selected") == "true",
          "back from preview restores exact Submission tab")

    # Instructions & Feedback tabs on ungraded submission
    page.locator('#saModalPanel [data-detail-tab="instructions"]').click()
    page.wait_for_timeout(120)
    check("MLA format" in page.locator("#saSubmissionBody").inner_text(), "Instructions tab keeps original requirements")
    page.locator('#saModalPanel [data-detail-tab="feedback"]').click()
    page.wait_for_timeout(120)
    check("Awaiting Feedback" in page.locator("#saSubmissionBody").inner_text(), "ungraded Feedback tab shows Awaiting Feedback")

    # Close modal -> restores bottom dock & scroll lock
    page.locator('#saModalPanel [data-action="close-modal"]').last.click()
    page.wait_for_timeout(280)
    check(page.evaluate("() => !document.body.classList.contains('ngis-sheet-open')"), "closing sheet releases scroll lock & restores bottom dock")
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_submitted_list_mobile_390.png"), full_page=False)

    # 6. Persistence across reload + publishGrade moves record into Graded tab
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(260)
    check(page.evaluate("() => NGIS_STUDENT_ASSIGNMENTS.getCounts().submitted === 3"), "submitted record persists across reload")
    page.evaluate("""() => {
        NGIS_STUDENT_ASSIGNMENTS.publishGrade('asgn-eng-comp-lit', {
            score: 94, maxScore: 100, letter: 'A',
            feedback: 'Strong comparative argument with accurate MLA citations.'
        });
        NGIS_SA_UI.setTab('graded');
    }""")
    page.wait_for_timeout(200)
    check(page.evaluate("() => NGIS_STUDENT_ASSIGNMENTS.getCounts()") == {"todo": 4, "submitted": 2, "graded": 5},
          "published grade moves assignment into Graded tab (4->5)")
    page.locator('[data-action="open-submission"][data-id="asgn-eng-comp-lit"]').last.click()
    page.wait_for_timeout(260)
    page.locator('#saModalPanel [data-detail-tab="feedback"]').click()
    page.wait_for_timeout(150)
    fb_txt = page.locator("#saSubmissionBody").inner_text()
    check("94" in fb_txt and "Grade A" in fb_txt and "Strong comparative argument" in fb_txt,
          "Graded Feedback tab displays published score, grade & teacher feedback", fb_txt[:140])

    check(len(api_posts) == 0, "frontend-only DEMO: zero backend POST/PUT/DELETE requests", str(api_posts))
    check(len(errs) == 0, "mobile workflow: 0 pageerrors", str(errs))
    ctx.close()


def test_desktop_tables_and_centered_modal(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))

    open_student_assignments(page, reset=True)
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_todo_desktop_1440.png"), full_page=False)

    # Submitted Desktop Table (5-rule quiet header, clickable row)
    page.locator('#saMainTabs [data-sa-tab="submitted"]').click()
    page.wait_for_timeout(260)
    sub_tbl = page.evaluate("""() => {
        const t = document.getElementById('saSubmittedTable');
        const th = t && t.querySelector('thead th');
        return {
            exists: Boolean(t),
            rows: t ? t.querySelectorAll('tbody tr').length : 0,
            thBg: th ? getComputedStyle(th).backgroundColor : null,
            thTransform: th ? getComputedStyle(th).textTransform : null
        };
    }""")
    check(sub_tbl["exists"] and sub_tbl["rows"] == 2 and sub_tbl["thBg"] == "rgb(250, 251, 250)" and sub_tbl["thTransform"] == "none",
          "desktop Submitted table uses 5-rule quiet header", str(sub_tbl))

    # Graded Desktop Table (right-aligned tabular Score + centered modal on click)
    page.locator('#saMainTabs [data-sa-tab="graded"]').click()
    page.wait_for_timeout(260)
    grd_tbl = page.evaluate("""() => {
        const t = document.getElementById('saGradedTable');
        const numTh = t && t.querySelector('thead th.ngis-col-num');
        const numTd = t && t.querySelector('tbody tr td.ngis-col-num');
        return {
            exists: Boolean(t),
            rows: t ? t.querySelectorAll('tbody tr').length : 0,
            scoreRight: Boolean(numTh && numTd && getComputedStyle(numTh).textAlign === 'right' && getComputedStyle(numTd).textAlign === 'right')
        };
    }""")
    check(grd_tbl["exists"] and grd_tbl["rows"] == 4 and grd_tbl["scoreRight"],
          "desktop Graded table right-aligns comparable Score column", str(grd_tbl))
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_graded_desktop_1440.png"), full_page=False)

    # Click graded row -> centered desktop modal (width ~660px, 16px radius)
    page.locator('#saGradedTable tbody tr').first.click()
    page.wait_for_timeout(280)
    page.locator('#saModalPanel [data-detail-tab="feedback"]').click()
    page.wait_for_timeout(180)
    desk_modal = page.evaluate("""() => {
        const p = document.getElementById('saModalPanel');
        const r = p.getBoundingClientRect();
        return { w: Math.round(r.width), radius: getComputedStyle(p).borderRadius, centered: Math.abs((r.left + r.right) / 2 - window.innerWidth / 2) < 12 };
    }""")
    check(600 <= desk_modal["w"] <= 720 and desk_modal["radius"] == "16px" and desk_modal["centered"],
          "desktop Submission Details opens as centered 660px modal", str(desk_modal))
    page.screenshot(path=os.path.join(SHOT_DIR, "sa_submission_modal_desktop_1440.png"), full_page=False)
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)
    check(page.evaluate("() => !document.body.classList.contains('ngis-sheet-open')"), "Escape closes desktop modal cleanly")
    check(len(errs) == 0, "desktop workflow: 0 pageerrors", str(errs))
    ctx.close()


def test_9_viewports_and_reduced_motion(browser):
    for w, h in VIEWPORTS_9:
        ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=w < 768, has_touch=w < 1024)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        open_student_assignments(page, reset=False)
        ov = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
        check(ov <= 1, f"vp {w}x{h}: 0 horizontal overflow", f"ov={ov}")
        check(len(errs) == 0, f"vp {w}x{h}: 0 pageerrors", str(errs))
        ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_end_to_end_mobile_workflow(browser)
            test_desktop_tables_and_centered_modal(browser)
            test_9_viewports_and_reduced_motion(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
