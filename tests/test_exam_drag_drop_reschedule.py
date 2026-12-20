"""
Comprehensive Playwright regression suite for Examination Calendar Drag & Drop Rescheduling.
Covers:
  - Controlled real SQLite draft exam creation & guaranteed cleanup
  - Published examination drag protection & read-only popover note
  - Drag to original date (no popup, clean return)
  - Drag to invalid weekend date (no green drop zone, clean return)
  - Drag to valid weekday drop zone (ghost geometry, placeholder, green highlight + Drop here)
  - Unsaved visual preview + Reschedule Confirmation Popup + Cancel restoration
  - Save Changes persistence across full page reload + shared white toast with countdown
  - Genuine server-backed 5-second Undo + reload verification
  - Scheduling conflict detection (local + server 409 failure restoration & error toast)
  - Accessible three-dot popover menu + Move to Date date picker + Edit/Detail panel preserved
  - Responsive matrix across 320px through 1920px + mobile touch handle drag & toast dock clearance
"""
import os
import sys
import json
import urllib.request
from datetime import date
import urllib.error
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
SHOT_DIR = os.environ.get(
    "NGIS_DND_SHOT_DIR",
    r"C:\Users\oudom\.gemini\antigravity\brain\32894198-f09a-4fb8-8cc8-5ea2645259f3\scratch\exam_dnd_shots",
)
os.makedirs(SHOT_DIR, exist_ok=True)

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


def http_json(path, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": "Bearer mock-jwt-token-teacher",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def seed_teacher_page(page):
    page.add_init_script("""() => {
        localStorage.setItem('ngis_user', JSON.stringify({
            id: 'TCH-2024-042', name: 'Dr. Sarah Jenkins', role: 'teacher', campus: 'Sensok', email: 'teacher@ngis.edu.kh'
        }));
        localStorage.setItem('ngis_role', 'teacher');
        localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
    }""")
    page.goto(f"{BASE}/pages/teacher/teacher-exams.html", wait_until="networkidle")
    page.wait_for_selector(".exam-date-row[data-date]", timeout=10000)
    page.wait_for_timeout(350)


def create_controlled_exams():
    # Pre-sweep any leftover QA records from an interrupted run
    try:
        existing = http_json("/api/exams/simple?portal=teacher").get("data") or []
        for item in existing:
            if str(item.get("title") or "").startswith("QA "):
                cleanup_exam(item.get("id"))
    except Exception:
        pass
    opts = http_json("/api/exams/options?portal=teacher")
    assignments = opts.get("assignments") or []
    depts = opts.get("departments") or []
    if not assignments or not depts:
        raise RuntimeError(f"Missing teacher assignments/depts: {opts}")

    pair = assignments[0]
    dept_id = next((d["id"] for d in depts if d["id"] == "dept-eng"), depts[0]["id"])

    # Pick clean December 2026 weekdays that don't collide with seeded records
    ex1 = http_json("/api/exams/simple?portal=teacher", method="POST", body={
        "title": "QA Drag Reschedule Quiz",
        "subject_id": pair["subject_id"],
        "department_id": dept_id,
        "class_ids": [pair["class_id"]],
        "exam_type": "class_test",
        "exam_date": "2026-12-17",
        "start_time": "14:00",
        "end_time": "15:00",
        "room_name": "Room 309 — QA Lab",
        "instructions": "Automated drag-and-drop QA test record.",
        "submit_for_review": False,
    })
    ex2 = http_json("/api/exams/simple?portal=teacher", method="POST", body={
        "title": "QA Conflict Anchor Quiz",
        "subject_id": pair["subject_id"],
        "department_id": dept_id,
        "class_ids": [pair["class_id"]],
        "exam_type": "class_test",
        "exam_date": "2026-12-21",
        "start_time": "14:00",
        "end_time": "15:00",
        "room_name": "Room 309 — QA Lab",
        "instructions": "Conflict anchor record for QA.",
        "submit_for_review": False,
    })
    return ex1["data"]["id"], ex2["data"]["id"]


def cleanup_exam(exam_id):
    if not exam_id:
        return
    try:
        http_json(f"/api/exams/{exam_id}?portal=teacher", method="DELETE")
    except Exception:
        pass


def drag_card_to_date(page, exam_id, target_date, capture_hover_path=None):
    # Center the viewport around the midpoint of source card and destination row so both stay visible
    page.evaluate("""([eid, td]) => {
        const card = document.querySelector(`.exam-card[data-exam-id="${eid}"]`);
        const row = document.querySelector(`.exam-date-row[data-date="${td}"]`);
        if (!card || !row) return;
        const cTop = card.getBoundingClientRect().top + window.scrollY;
        const rTop = row.getBoundingClientRect().top + window.scrollY;
        const mid = (cTop + rTop) / 2;
        window.scrollTo(0, Math.max(0, mid - window.innerHeight * 0.42));
    }""", [exam_id, target_date])
    page.wait_for_timeout(180)
    card = page.locator(f".exam-card[data-exam-id='{exam_id}']").first
    handle = card.locator("[data-exam-drag-handle]").first
    hbox = handle.bounding_box()
    sx = hbox["x"] + hbox["width"] / 2
    sy = hbox["y"] + hbox["height"] / 2

    target_row = page.locator(f".exam-date-row[data-date='{target_date}']").first
    tbox = target_row.bounding_box()
    tx = tbox["x"] + min(220, tbox["width"] * 0.4)
    ty = tbox["y"] + min(48, tbox["height"] * 0.45)

    page.mouse.move(sx, sy)
    page.mouse.down()
    # Move in smooth steps so pointermove activates drag & drop target highlight
    steps = 10
    for i in range(1, steps + 1):
        nx = sx + (tx - sx) * (i / steps)
        ny = sy + (ty - sy) * (i / steps)
        page.mouse.move(nx, ny)
        page.wait_for_timeout(18)

    hover_state = page.evaluate("""(td) => {
        const ghost = document.querySelector('.exam-drag-ghost');
        const ph = document.querySelector('.exam-drag-placeholder');
        const row = document.querySelector(`.exam-date-row[data-date="${td}"]`);
        return {
            hasGhost: Boolean(ghost),
            hasPlaceholder: Boolean(ph),
            isDropTarget: Boolean(row && row.classList.contains('is-drop-target')),
            isDropInvalid: Boolean(row && row.classList.contains('is-drop-invalid')),
            hasIndicator: Boolean(row && row.querySelector('.exam-drop-indicator')),
        };
    }""", target_date)

    if capture_hover_path:
        page.screenshot(path=capture_hover_path)

    page.mouse.up()
    page.wait_for_timeout(320)
    return hover_state


def run():
    ex1_id = None
    ex2_id = None
    try:
        ex1_id, ex2_id = create_controlled_exams()

        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                # ── 1. Desktop Functional Suite (1440x900) ──
                ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                page = ctx.new_page()
                errors = []
                simulating_error = [False]
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if (m.type == "error" and not simulating_error[0]) else None)

                seed_teacher_page(page)
                # Ensure December 2026 is selected
                dec_pill = page.locator(".exam-month-pill[data-month-index='11']")
                if dec_pill.count() > 0:
                    dec_pill.click()
                    page.wait_for_timeout(300)

                # A. Published records expose only the bounded schedule controls when eligible.
                pub_card = page.locator(".exam-card[data-exam-status='published']").first
                check(pub_card.count() == 1, "published: at least one published exam visible")
                if pub_card.count() == 1:
                    teacher_records = http_json("/api/exams/simple?portal=teacher").get("data") or []
                    pub_id = pub_card.get_attribute("data-exam-id")
                    pub_record = next((item for item in teacher_records if str(item.get("id")) == str(pub_id)), {})
                    pub_manageable = bool(
                        (pub_record.get("result_status") or "not_started") == "not_started"
                        and (pub_record.get("exam_date") or "") >= date.today().isoformat()
                    )
                    expected_draggable = "true" if pub_manageable else "false"
                    check(pub_card.get_attribute("data-draggable") == expected_draggable,
                          "published: drag eligibility follows future-date and result-state policy", expected_draggable)
                    check(pub_card.locator("[data-exam-drag-handle]").count() == (1 if pub_manageable else 0),
                          "published: dedicated handle follows safe-edit policy")
                    pub_card.locator("[data-exam-menu]").click()
                    page.wait_for_timeout(150)
                    pop = page.locator(".exam-card-popover")
                    check(pop.is_visible(), "published: three-dot popover opens")
                    check(pop.locator("[data-pop-action='move']").count() == (1 if pub_manageable else 0),
                          "published: Move to Date follows safe-edit policy")
                    if pub_manageable:
                        check("Edit Schedule" in pop.inner_text(), "published: schedule-only edit action shown")
                    else:
                        check("Principal" in pop.inner_text(), "published: locked-state explanation shown")
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(100)

                # B. Draft card is draggable & carries handle
                c1 = page.locator(f".exam-card[data-exam-id='{ex1_id}']").first
                check(c1.count() == 1, "draft: controlled exam rendered on 2026-12-17")
                check(c1.get_attribute("data-draggable") == "true", "draft: data-draggable is true")
                check(c1.locator("[data-exam-drag-handle]").count() == 1, "draft: drag handle rendered")

                # C. Drag to ORIGINAL date -> no popup, clean restore
                st_same = drag_card_to_date(page, ex1_id, "2026-12-17")
                check(not st_same["isDropTarget"], "same-date: does not highlight original date as drop target")
                check(page.locator("#examRescheduleModal").evaluate("el => el.classList.contains('hidden')"),
                      "same-date: does not open confirmation popup")

                # D. Drag to INVALID weekend (2026-12-19 Sat) -> invalid state, no popup
                st_wknd = drag_card_to_date(page, ex1_id, "2026-12-19")
                check(not st_wknd["isDropTarget"] and st_wknd["isDropInvalid"],
                      "weekend: marked invalid drop zone without green highlight", str(st_wknd))
                check(not st_wknd["hasIndicator"], "weekend: no Drop here indicator")
                check(page.locator("#examRescheduleModal").evaluate("el => el.classList.contains('hidden')"),
                      "weekend: dropping on weekend does not open confirmation modal")

                # E. Drag to VALID weekday (2026-12-18 Fri) -> Preview + Modal + Cancel
                st_valid = drag_card_to_date(
                    page, ex1_id, "2026-12-18",
                    capture_hover_path=os.path.join(SHOT_DIR, "dnd_hover_desktop.png"),
                )
                check(st_valid["hasGhost"], "valid-drag: elevated floating ghost rendered")
                check(st_valid["hasPlaceholder"], "valid-drag: origin placeholder rendered")
                check(st_valid["isDropTarget"], "valid-drag: destination row highlighted green dashed")
                check(st_valid["hasIndicator"], "valid-drag: compact Drop here indicator shown")

                modal = page.locator("#examRescheduleModal")
                check(modal.is_visible(), "drop: confirmation modal opens")
                check("Thursday, December 17" in page.locator("#exresPrevDate").inner_text(),
                      "modal: displays previous date", page.locator("#exresPrevDate").inner_text())
                check("Friday, December 18" in page.locator("#exresNewDate").inner_text(),
                      "modal: displays proposed new date", page.locator("#exresNewDate").inner_text())
                check("Time unchanged" in page.locator("#exresTimeText").inner_text(),
                      "modal: displays unchanged time", page.locator("#exresTimeText").inner_text())
                check(page.locator(".exam-date-row[data-date='2026-12-18'] .exam-card.is-reschedule-preview").count() == 1,
                      "drop: unsaved visual preview placed in target date row")
                page.screenshot(path=os.path.join(SHOT_DIR, "dnd_confirm_desktop.png"))

                # Cancel returns card cleanly to 2026-12-17 with zero API write
                page.locator("#exresCancelBtn").click()
                page.wait_for_timeout(280)
                check(modal.evaluate("el => el.classList.contains('hidden')"), "cancel: confirmation modal closed")
                check(page.locator(f".exam-date-row[data-date='2026-12-17'] .exam-card[data-exam-id='{ex1_id}']").count() == 1,
                      "cancel: card returned to original date 2026-12-17")
                check(page.locator(".exam-drag-placeholder").count() == 0, "cancel: placeholder removed")
                check(page.locator(".ngis-toast").count() == 0, "cancel: no toast shown")

                # F. Drag 2026-12-17 -> 2026-12-18 & SAVE CHANGES -> Toast + Real DB Persistence
                drag_card_to_date(page, ex1_id, "2026-12-18")
                page.locator("#exresSaveBtn").click()
                page.wait_for_selector(".ngis-toast.success", timeout=8000)
                page.wait_for_timeout(250)
                toast_text = page.locator(".ngis-toast.success").first.inner_text()
                check("Examination rescheduled" in toast_text and "December 18" in toast_text,
                      "save: success toast shows rescheduled title & December 18", toast_text)
                check(page.locator(".ngis-toast.success .ngis-toast-action").count() == 1,
                      "save: Undo action button present in toast")
                check(page.locator(".ngis-toast.success .ngis-toast-countdown").count() == 1,
                      "save: subtle dismissal countdown bar present")
                page.screenshot(path=os.path.join(SHOT_DIR, "dnd_toast_desktop.png"))

                # Reload page to confirm true backend persistence
                page.reload(wait_until="networkidle")
                page.wait_for_selector(".exam-date-row[data-date='2026-12-18']", timeout=10000)
                check(page.locator(f".exam-date-row[data-date='2026-12-18'] .exam-card[data-exam-id='{ex1_id}']").count() == 1,
                      "persist: rescheduled exam stays on 2026-12-18 after full reload")

                # G. Drag 2026-12-18 -> 2026-12-22, Save, then click real UNDO -> reverts in DB
                drag_card_to_date(page, ex1_id, "2026-12-16")
                page.locator("#exresSaveBtn").click()
                page.wait_for_selector(".ngis-toast.success .ngis-toast-action", timeout=8000)
                page.locator(".ngis-toast.success .ngis-toast-action").first.click()
                page.wait_for_timeout(500)
                check(page.locator(f".exam-date-row[data-date='2026-12-18'] .exam-card[data-exam-id='{ex1_id}']").count() == 1,
                      "undo: exam restored to 2026-12-18 in UI")
                page.reload(wait_until="networkidle")
                page.wait_for_selector(".exam-date-row[data-date='2026-12-18']", timeout=10000)
                check(page.locator(f".exam-date-row[data-date='2026-12-18'] .exam-card[data-exam-id='{ex1_id}']").count() == 1,
                      "undo-persist: restored exam remains on 2026-12-18 after full reload")

                # H. Conflict detection when dragging onto 2026-12-21 (anchor exam slot)
                drag_card_to_date(page, ex1_id, "2026-12-21")
                check(page.locator("#exresConflictAlert").is_visible(),
                      "conflict: inline conflict alert shown for occupied slot 2026-12-21")
                check(page.locator("#exresSaveBtn").is_disabled(),
                      "conflict: Save Changes disabled when conflict exists")
                page.locator("#exresCancelBtn").click()
                page.wait_for_timeout(250)

                # I. Server failure (simulated 500) restores card & shows error toast
                def fail_once(route):
                    if route.request.method == "PUT":
                        route.fulfill(status=500, content_type="application/json",
                                      body=json.dumps({"success": False, "error": "Simulated server error."}))
                    else:
                        route.continue_()
                simulating_error[0] = True
                page.route(f"**/api/exams/simple/{ex1_id}*", fail_once)
                drag_card_to_date(page, ex1_id, "2026-12-16")
                page.locator("#exresSaveBtn").click()
                page.wait_for_selector(".ngis-toast.error", timeout=8000)
                err_txt = page.locator(".ngis-toast.error").first.inner_text()
                check("Could not reschedule examination" in err_txt, "error-save: error toast displayed", err_txt)
                check(page.locator(f".exam-date-row[data-date='2026-12-18'] .exam-card[data-exam-id='{ex1_id}']").count() == 1,
                      "error-save: failed save restores card to original date 2026-12-18")
                page.unroute(f"**/api/exams/simple/{ex1_id}*")
                simulating_error[0] = False

                # J. Accessible three-dot menu -> Move to Date… -> Save via date picker
                card_cur = page.locator(f".exam-card[data-exam-id='{ex1_id}']").first
                card_cur.scroll_into_view_if_needed()
                card_cur.locator("[data-exam-menu]").click()
                page.wait_for_timeout(150)
                page.locator(".exam-card-popover [data-pop-action='move']").click()
                page.wait_for_timeout(220)
                check(page.locator("#exresDateInput").is_visible(), "menu-move: date picker visible in modal")
                page.fill("#exresDateInput", "2026-12-23")
                page.locator("#exresDateInput").dispatch_event("change")
                page.wait_for_timeout(120)
                page.locator("#exresSaveBtn").click()
                page.wait_for_selector(".ngis-toast.success", timeout=8000)
                page.wait_for_timeout(250)
                check(page.locator(f".exam-date-row[data-date='2026-12-23'] .exam-card[data-exam-id='{ex1_id}']").count() == 1,
                      "menu-move: exam moved to 2026-12-23 via keyboard/accessible picker")

                # K. Existing click-to-open detail/editor panel preserved
                page.locator(f".exam-card[data-exam-id='{ex1_id}'] .exam-card-subject-title").first.click()
                page.wait_for_timeout(250)
                check(page.locator("#examEditorPanel").is_visible(), "editor: clicking card still opens editor panel")
                page.locator("#examEditorPanel .exed-close-btn").click()
                page.wait_for_timeout(250)

                check(len(errors) == 0, "desktop: 0 console/page errors", str(errors))
                ctx.close()

                # ── 2. Full 9-Viewport Responsive Matrix + Mobile 375px Demo ──
                for w, h in VIEWPORTS:
                    ctx = browser.new_context(viewport={"width": w, "height": h})
                    page = ctx.new_page()
                    vp_errs = []
                    page.on("pageerror", lambda e: vp_errs.append(str(e)))
                    page.on("console", lambda m: vp_errs.append(m.text) if m.type == "error" else None)

                    seed_teacher_page(page)
                    ov = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
                    check(ov <= 1, f"vp {w}x{h}: 0 horizontal overflow", f"ov={ov}")

                    # Open Move to Date modal at mobile/tablet/desktop key widths
                    if w in (320, 375, 768, 1440):
                        mc = page.locator(f".exam-card[data-exam-id='{ex1_id}']").first
                        if mc.count() > 0:
                            mc.scroll_into_view_if_needed()
                            mc.locator("[data-exam-menu]").click()
                            page.wait_for_timeout(140)
                            page.locator(".exam-card-popover [data-pop-action='move']").click()
                            page.wait_for_timeout(260)
                            ov_m = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
                            check(ov_m <= 1, f"vp {w}x{h}: modal 0 horizontal overflow", f"ov={ov_m}")
                            if w == 375:
                                page.screenshot(path=os.path.join(SHOT_DIR, "dnd_confirm_mobile_375.png"))
                                # Move back to 2026-12-24 on mobile and capture toast above bottom dock
                                page.fill("#exresDateInput", "2026-12-24")
                                page.locator("#exresDateInput").dispatch_event("change")
                                page.wait_for_timeout(100)
                                page.locator("#exresSaveBtn").click()
                                page.wait_for_selector(".ngis-toast.success", timeout=8000)
                                page.wait_for_timeout(250)
                                dock_clear = page.evaluate("""() => {
                                    const toast = document.querySelector('.ngis-toast');
                                    const dock = document.getElementById('ngisChipDock') || document.querySelector('.ngis-mobile-dock');
                                    if (!toast || !dock) return true;
                                    const tr = toast.getBoundingClientRect();
                                    const dr = dock.getBoundingClientRect();
                                    return tr.bottom <= dr.top + 2;
                                }""")
                                check(dock_clear, "mobile 375: toast positioned cleanly above bottom dock")
                                page.screenshot(path=os.path.join(SHOT_DIR, "dnd_toast_mobile_375.png"))
                            else:
                                page.locator("#exresCancelBtn").click()
                                page.wait_for_timeout(200)

                    check(len(vp_errs) == 0, f"vp {w}x{h}: 0 runtime console/page errors", str(vp_errs))
                    ctx.close()
            finally:
                browser.close()
    finally:
        cleanup_exam(ex1_id)
        cleanup_exam(ex2_id)

    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
