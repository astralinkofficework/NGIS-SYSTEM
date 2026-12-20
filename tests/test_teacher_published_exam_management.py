"""Live browser regression for bounded published-exam schedule management.

Creates one temporary published exam, verifies the schedule-only editor and
persistent published drag-and-drop, then cancels and archives the test record.
The academic database is only changed through existing authenticated APIs.
"""
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE", "http://127.0.0.1:3000")
TEACHER = "mock-jwt-token-teacher"
PRINCIPAL = "mock-jwt-token-principal"
ADMIN = "mock-jwt-token-admin"
STUDENT = "mock-jwt-token-student"


def api(path, method="GET", body=None, token=TEACHER):
    headers = {"Accept": "application/json", "Authorization": "Bearer " + token}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BASE + path, method=method, headers=headers, data=data)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read() or b"{}")
        except Exception:
            return exc.code, {}


def free_weekdays(existing, class_id, subject_id, exam_type, room_name):
    today = date.today()
    first = today + timedelta(days=7)
    candidates = []
    month_key = None
    for offset in range(0, 180):
        candidate = first + timedelta(days=offset)
        if candidate.weekday() >= 5:
            continue
        key = (candidate.year, candidate.month)
        if month_key is not None and key != month_key:
            if len(candidates) >= 3:
                break
            candidates = []
        month_key = key
        day = candidate.isoformat()
        conflict = False
        for exam in existing:
            if exam.get("exam_date") != day or exam.get("status") in ("cancelled", "rejected", "deleted"):
                continue
            if not ("16:00" < (exam.get("end_time") or "00:00") and "17:00" > (exam.get("start_time") or "23:59")):
                continue
            classes = [str(value) for value in (exam.get("class_ids") or [])]
            same_class = str(class_id) in classes
            same_assessment = (exam.get("subject_id") == subject_id and exam.get("exam_type") == exam_type)
            same_room = str(exam.get("room_name") or "").strip().lower() == room_name.lower()
            same_teacher = exam.get("teacher_id") == "TCH-2024-042"
            if same_class or same_assessment or same_room or same_teacher:
                conflict = True
                break
        if not conflict:
            candidates.append(day)
            if len(candidates) == 3:
                return candidates
    raise RuntimeError("Could not find three conflict-free future weekdays in one month.")


def create_published_exam():
    code, options = api("/api/exams/options?portal=teacher")
    if code != 200:
        raise RuntimeError("Teacher options failed: " + repr(options))
    pairs = options.get("assignments") or []
    pair = next((item for item in pairs if item.get("subject_id") == "subj-eng" and item.get("class_id") == "cls-10a"), None)
    if pair is None and pairs:
        pair = pairs[0]
    if pair is None:
        raise RuntimeError("No teacher subject/class assignment is available.")

    code, admin_records = api("/api/exams/simple?portal=admin", token=ADMIN)
    if code != 200:
        raise RuntimeError("Admin schedule read failed: " + repr(admin_records))
    suffix = uuid.uuid4().hex[:7].upper()
    room_name = "QA Published Room " + suffix
    dates = free_weekdays(admin_records.get("data") or [], pair["class_id"], pair["subject_id"], "class_test", room_name)
    payload = {
        "title": "QA Published Schedule " + suffix,
        "subject_id": pair["subject_id"],
        "department_id": "dept-eng",
        "class_ids": [pair["class_id"]],
        "exam_type": "class_test",
        "exam_date": dates[0],
        "start_time": "16:00",
        "end_time": "17:00",
        "room_name": room_name,
        "instructions": "Temporary published schedule-management regression record.",
        "submit_for_review": True,
    }
    code, created = api("/api/exams/simple", "POST", payload, TEACHER)
    if code != 201:
        raise RuntimeError("Temporary exam creation failed: " + repr(created))
    exam_id = created["data"]["id"]
    code, reviewed = api("/api/exams/simple/" + exam_id + "/review", "POST", {"decision": "approve"}, PRINCIPAL)
    if code != 200:
        raise RuntimeError("Principal review failed: " + repr(reviewed))
    code, published = api("/api/exams/simple/" + exam_id + "/publish", "POST", {}, PRINCIPAL)
    if code != 200:
        raise RuntimeError("Principal publication failed: " + repr(published))
    return exam_id, dates, room_name


def cleanup(exam_id):
    if not exam_id:
        return
    code, body = api("/api/exams/simple?portal=teacher")
    current = next((item for item in body.get("data", []) if item.get("id") == exam_id), None) if code == 200 else None
    if not current:
        return
    if current.get("status") == "published":
        code, body = api("/api/exams/simple/" + exam_id + "/cancel", "POST", {})
        if code != 200:
            raise RuntimeError("Test exam cancellation cleanup failed: " + repr(body))
    code, body = api("/api/exams/" + exam_id, "DELETE")
    if code != 200:
        raise RuntimeError("Test exam archival cleanup failed: " + repr(body))


def drag_card_to_date(page, exam_id, target_date):
    page.evaluate("""([eid, target]) => {
        const card = document.querySelector(`.exam-card[data-exam-id="${eid}"]`);
        const row = document.querySelector(`.exam-date-row[data-date="${target}"]`);
        if (!card || !row) return;
        const from = card.getBoundingClientRect().top + window.scrollY;
        const to = row.getBoundingClientRect().top + window.scrollY;
        window.scrollTo(0, Math.max(0, (from + to) / 2 - window.innerHeight * 0.42));
    }""", [exam_id, target_date])
    page.wait_for_timeout(150)
    handle = page.locator(f".exam-card[data-exam-id='{exam_id}'] [data-exam-drag-handle]").first
    handle_box = handle.bounding_box()
    row_box = page.locator(f".exam-date-row[data-date='{target_date}']").first.bounding_box()
    sx, sy = handle_box["x"] + handle_box["width"] / 2, handle_box["y"] + handle_box["height"] / 2
    tx, ty = row_box["x"] + min(220, row_box["width"] * 0.4), row_box["y"] + min(48, row_box["height"] * 0.45)
    page.mouse.move(sx, sy)
    page.mouse.down()
    for step in range(1, 11):
        page.mouse.move(sx + (tx - sx) * step / 10, sy + (ty - sy) * step / 10)
        page.wait_for_timeout(18)
    hover = page.evaluate("""(target) => {
        const row = document.querySelector(`.exam-date-row[data-date="${target}"]`);
        const card = document.querySelector('.exam-card.is-drag-origin-hidden, .exam-card.is-reschedule-preview');
        return {dropTarget: Boolean(row && row.classList.contains('is-drop-target')),
                invalid: Boolean(row && row.classList.contains('is-drop-invalid')),
                cardDraggable: card && card.getAttribute('data-draggable'),
                ghost: Boolean(document.querySelector('.exam-drag-ghost')),
                handle: Boolean(document.querySelector('[data-exam-drag-handle]'))};
    }""", target_date)
    page.mouse.up()
    if not hover["dropTarget"]:
        raise RuntimeError("Published drag did not produce a valid drop preview: " + repr(hover))
    page.wait_for_selector("#examRescheduleModal.is-open", timeout=5000)


def run():
    exam_id = None
    passed = 0
    failures = []

    def check(name, condition, detail=""):
        nonlocal passed
        if condition:
            passed += 1
            print("PASS " + name)
        else:
            failures.append(name + (": " + str(detail) if detail else ""))
            print("FAIL " + name + (" — " + str(detail) if detail else ""))

    try:
        exam_id, dates, room_name = create_published_exam()
        first_date, edit_date, drag_date = dates
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.add_init_script("""() => {
                localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
                localStorage.setItem('ngis_demo_mode', '0');
                localStorage.setItem('ngis_user', JSON.stringify({id: 'TCH-2024-042', name: 'Dr. Sarah Jenkins', role: 'teacher'}));
            }""")
            page.goto(BASE + "/pages/teacher/teacher-exams.html", wait_until="networkidle")
            year, month = int(first_date[:4]), int(first_date[5:7]) - 1
            page.select_option("#examYearSelect", str(year))
            page.locator(f".exam-month-pill[data-month-index='{month}']").click()
            page.wait_for_timeout(250)

            card = page.locator(f".exam-card[data-exam-id='{exam_id}']")
            check("published QA schedule is rendered", card.count() == 1)
            check("eligible published record is draggable", card.get_attribute("data-draggable") == "true")
            page.locator(f".exam-card[data-exam-id='{exam_id}'] [data-exam-edit]").click()
            page.wait_for_timeout(200)
            edit_state = page.evaluate("""() => ({
                title: document.getElementById('examEditorTitle').textContent.trim(),
                formVisible: !document.getElementById('examFormView').classList.contains('hidden'),
                submitHidden: document.getElementById('exedSubmitBtn').classList.contains('hidden'),
                saveText: document.getElementById('exedDraftText').textContent.trim(),
                titleLocked: document.getElementById('exedTitle').disabled,
                subjectLocked: document.getElementById('exedSubject').disabled,
                dateEnabled: !document.getElementById('exedDate').disabled,
                startEnabled: !document.getElementById('exedStart').disabled,
                roomEnabled: !document.getElementById('exedRoom').disabled,
                instructionsEnabled: !document.getElementById('exedInstructions').disabled,
                attachmentLocked: document.getElementById('exedAttachmentBtn').disabled
            })""")
            check("published editor exposes schedule-only fields", edit_state["title"] == "Edit Published Schedule"
                  and edit_state["formVisible"] and edit_state["submitHidden"] and edit_state["saveText"] == "Save Schedule"
                  and edit_state["titleLocked"] and edit_state["subjectLocked"] and edit_state["dateEnabled"]
                  and edit_state["startEnabled"] and edit_state["roomEnabled"] and edit_state["instructionsEnabled"]
                  and edit_state["attachmentLocked"], edit_state)

            page.fill("#exedDate", edit_date)
            page.fill("#exedRoom", room_name + " Updated")
            page.locator("#exedDraftBtn").click()
            page.wait_for_selector(".ngis-toast.success", timeout=8000)
            code, current = api("/api/exams/simple?portal=teacher")
            saved = next(item for item in current["data"] if item["id"] == exam_id)
            check("published editor persists safe schedule correction in place",
                  code == 200 and saved["id"] == exam_id and saved["status"] == "published"
                  and saved["exam_date"] == edit_date and saved["room_name"] == room_name + " Updated",
                  (code, saved.get("status"), saved.get("exam_date"), saved.get("room_name")))
            student_exams = api("/api/exams/student", token=STUDENT)[1].get("exams", [])
            check("updated published record remains visible to enrolled students",
                  any(item.get("id") == exam_id and item.get("exam_date") == edit_date for item in student_exams))

            drag_card_to_date(page, exam_id, drag_date)
            check("published drag opens explicit confirmation", page.locator("#examRescheduleModal").is_visible())
            page.locator("#exresSaveBtn").click()
            page.wait_for_selector(".ngis-toast.success", timeout=8000)
            code, current = api("/api/exams/simple?portal=teacher")
            saved = next(item for item in current["data"] if item["id"] == exam_id)
            check("published drag persists while preserving publication and exam identity",
                  code == 200 and saved["id"] == exam_id and saved["status"] == "published"
                  and saved["exam_date"] == drag_date,
                  (code, saved.get("status"), saved.get("exam_date")))

            page.wait_for_selector(f".exam-card[data-exam-id='{exam_id}'][data-exam-date='{drag_date}']", timeout=8000)
            page.wait_for_timeout(350)
            for width, height in [(320, 740), (375, 812), (390, 844), (430, 932),
                                  (768, 1024), (1024, 768), (1280, 900), (1440, 900), (1920, 1080)]:
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_selector(f".exam-card[data-exam-id='{exam_id}'][data-exam-date='{drag_date}']", timeout=5000)
                page.wait_for_timeout(80)
                card = page.locator(f".exam-card[data-exam-id='{exam_id}'][data-exam-date='{drag_date}']")
                card.scroll_into_view_if_needed()
                card.locator("[data-exam-edit]").click()
                page.wait_for_timeout(180)
                layout = page.evaluate("""() => {
                    const panel = document.getElementById('examEditorPanel');
                    const rect = panel.getBoundingClientRect();
                    const mobile = window.innerWidth <= 1023;
                    return {
                        visible: panel.classList.contains('panel-open') && getComputedStyle(panel).display !== 'none',
                        x: rect.x, right: rect.right, width: rect.width, viewport: window.innerWidth,
                        mobile: mobile,
                        backVisible: getComputedStyle(panel.querySelector('.exed-back-btn')).display !== 'none',
                        closeVisible: getComputedStyle(panel.querySelector('.exed-close-btn')).display !== 'none',
                        formVisible: !document.getElementById('examFormView').classList.contains('hidden'),
                        cancelVisible: getComputedStyle(document.getElementById('exedCancelBtn')).display !== 'none'
                            && !document.getElementById('exedCancelBtn').classList.contains('hidden'),
                        titleLocked: document.getElementById('exedTitle').disabled,
                        dateEnabled: !document.getElementById('exedDate').disabled,
                        overflow: document.documentElement.scrollWidth > window.innerWidth + 1
                    };
                }""")
                panel_geometry = (layout["visible"] and layout["x"] >= -1 and layout["right"] <= layout["viewport"] + 1
                                  and (layout["width"] >= layout["viewport"] - 2 if width <= 1023 else layout["width"] >= 400))
                navigation = layout["backVisible"] and not layout["closeVisible"] if width <= 1023 else layout["closeVisible"]
                check(f"published schedule-only editor fits {width}px viewport",
                      panel_geometry and navigation and layout["formVisible"] and layout["cancelVisible"]
                      and layout["titleLocked"] and layout["dateEnabled"] and not layout["overflow"], layout)
                if width <= 1023:
                    page.locator("#examEditorPanel .exed-back-btn").click()
                else:
                    page.locator("#examEditorPanel .exed-close-btn").click()
                page.wait_for_timeout(220)

            page.set_viewport_size({"width": 390, "height": 844})
            card = page.locator(f".exam-card[data-exam-id='{exam_id}']")
            card.scroll_into_view_if_needed()
            card.locator("[data-exam-menu]").click()
            page.wait_for_timeout(180)
            move_action = page.locator(".exam-card-popover [data-pop-action='move']")
            check("mobile published card menu offers Move to Date", move_action.is_visible())
            move_action.click()
            page.wait_for_selector("#examRescheduleModal.is-open", timeout=5000)
            page.fill("#exresDateInput", first_date)
            page.locator("#exresDateInput").dispatch_event("change")
            page.wait_for_timeout(140)
            # A prior successful save must not leave [aria-busy] on the button:
            # shared CSS uses pointer-events:none for that state and would block
            # every later Move to Date / drag confirmation in the same session.
            busy_state = page.evaluate("""() => {
                const btn = document.getElementById('exresSaveBtn');
                return {busy: btn.getAttribute('aria-busy'), disabled: btn.disabled,
                        pointerEvents: getComputedStyle(btn).pointerEvents,
                        hit: btn.contains(document.elementFromPoint(
                            btn.getBoundingClientRect().x + btn.getBoundingClientRect().width / 2,
                            btn.getBoundingClientRect().y + btn.getBoundingClientRect().height / 2))};
            }""")
            check("reschedule Save is clickable again after an earlier successful save",
                  busy_state["busy"] is None and not busy_state["disabled"]
                  and busy_state["pointerEvents"] != "none" and busy_state["hit"], busy_state)
            page.locator("#exresSaveBtn").click()
            page.wait_for_selector(".ngis-toast.success", timeout=8000)
            code, current = api("/api/exams/simple?portal=teacher")
            mobile_moved = next(item for item in current["data"] if item["id"] == exam_id)
            check("mobile Move to Date persists published schedule in place",
                  code == 200 and mobile_moved["id"] == exam_id and mobile_moved["status"] == "published"
                  and mobile_moved["exam_date"] == first_date,
                  (code, mobile_moved.get("status"), mobile_moved.get("exam_date")))

            card = page.locator(f".exam-card[data-exam-id='{exam_id}']")
            card.scroll_into_view_if_needed()
            card.locator("[data-exam-edit]").click()
            page.wait_for_timeout(180)
            page.once("dialog", lambda dialog: dialog.accept())
            page.locator("#exedCancelBtn").click()
            cancel_undo = page.locator("#ngisUndoStack .ngis-undo-toast").filter(has_text="Examination cancelled")
            cancel_undo.locator(".ngis-undo-btn").wait_for(state="visible", timeout=8000)
            code, current = api("/api/exams/simple?portal=teacher")
            cancelled = next(item for item in current["data"] if item["id"] == exam_id)
            check("mobile Cancel Schedule persists cancellation without deleting the exam",
                  code == 200 and cancelled["id"] == exam_id and cancelled["status"] == "cancelled",
                  (code, cancelled.get("id"), cancelled.get("status")))
            student_exams = api("/api/exams/student", token=STUDENT)[1].get("exams", [])
            check("cancelled schedule is omitted from the Student calendar",
                  not any(item.get("id") == exam_id for item in student_exams))
            cancel_undo.locator(".ngis-undo-btn").click()
            page.wait_for_timeout(350)
            code, current = api("/api/exams/simple?portal=teacher")
            restored = next(item for item in current["data"] if item["id"] == exam_id)
            check("mobile cancellation Undo restores the same published record",
                  code == 200 and restored["id"] == exam_id and restored["status"] == "published"
                  and restored["exam_date"] == first_date,
                  (code, restored.get("status"), restored.get("exam_date")))
            student_exams = api("/api/exams/student", token=STUDENT)[1].get("exams", [])
            check("restored schedule is visible again to enrolled students",
                  any(item.get("id") == exam_id and item.get("exam_date") == first_date for item in student_exams))
            check("no unhandled published-editor browser errors", not errors, errors)
            context.close()
            browser.close()
    except Exception as error:
        failures.append("exception: " + str(error))
        print("FAIL exception — " + str(error))
    finally:
        try:
            cleanup(exam_id)
        except Exception as error:
            failures.append("cleanup: " + str(error))
            print("FAIL cleanup — " + str(error))

    print("\n%d/%d" % (passed, passed + len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run())
