import json
import os
import sqlite3
import urllib.error
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3000"
ART_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".data", "academic.sqlite3")


def http_req(path, method="GET", headers=None, data=None):
    req = urllib.request.Request(BASE + path, method=method, headers=headers or {}, data=data)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def test_backend_security_and_data():
    print("[1/3] Running Student Exam Calendar backend data & permission tests...")
    stu_hdr = {"Authorization": "Bearer mock-jwt-token-student"}
    stu_json_hdr = {"Authorization": "Bearer mock-jwt-token-student", "Content-Type": "application/json"}

    # 1. Student gets only published exams for enrolled classes
    st, _, body = http_req("/api/exams/student", headers=stu_hdr)
    assert st == 200, f"Expected 200, got {st}"
    payload = json.loads(body.decode("utf-8"))
    assert payload["success"] is True
    assert payload.get("student_profile", {}).get("campus")
    assert len(payload.get("exams", [])) >= 8, f"Expected >= 8 seeded published exams, got {len(payload.get('exams', []))}"
    statuses = {e["status"] for e in payload["exams"]}
    assert statuses.issubset({"published", "completed", "results_processing", "results_published"}), f"Unpublished exam leaked: {statuses}"

    # Verify unpublished exams (EXM-2026-KHM-04 submitted, EXM-2026-HIS-06 needs_correction, EXM-2026-CHM-07 draft) are excluded
    exam_ids = {e["id"] for e in payload["exams"]}
    for hidden_id in ("EXM-2026-KHM-04", "EXM-2026-HIS-06", "EXM-2026-CHM-07"):
        assert hidden_id not in exam_ids, f"Unpublished exam {hidden_id} leaked to student!"

    # 2. Student cannot spoof ?role=admin to access another student's exams
    st, _, _ = http_req("/api/exams/student?role=admin&student_id=2026-STD-0144", headers=stu_hdr)
    assert st == 403, f"Expected 403 on student_id spoofing, got {st}"

    # 3. Student cannot create, edit, delete, submit, approve, or publish exams
    blocked = [
        ("POST", "/api/exams", json.dumps({"title": "Hack Exam"}).encode()),
        ("PUT", "/api/exams/EXM-2026-MTH-11", json.dumps({"title": "Edited"}).encode()),
        ("DELETE", "/api/exams/EXM-2026-MTH-11", None),
        ("POST", "/api/exams/EXM-2026-CHM-07/submit", json.dumps({}).encode()),
        ("POST", "/api/exams/EXM-2026-KHM-04/review", json.dumps({"decision": "approve"}).encode()),
        ("POST", "/api/exams/EXM-2026-MTH-11/publish", json.dumps({}).encode()),
        ("POST", "/api/exams/simple", json.dumps({"department_id": "math"}).encode()),
        ("PUT", "/api/exams/simple/EXM-2026-MTH-11", json.dumps({"department_id": "math"}).encode()),
    ]
    for method, path, data in blocked:
        st, _, _ = http_req(path, method=method, headers=stu_json_hdr, data=data)
        assert st == 403, f"Expected 403 for student {method} {path}, got {st}"

    # 4. Student attachment download/view: allowed for published enrolled exam, 403 for unpublished exam
    st, hdrs, pdf_bytes = http_req("/api/exams/student/EXM-2026-PHY-11/attachments/PHY_Formula_Reference_Sheet.pdf", headers=stu_hdr)
    assert st == 200 and pdf_bytes.startswith(b"%PDF-"), f"Published exam PDF failed: {st}"
    st_dl, hdrs_dl, pdf_dl = http_req("/api/exams/student/EXM-2026-PHY-11/attachments/PHY_Formula_Reference_Sheet.pdf?download=1", headers=stu_hdr)
    assert st_dl == 200 and "attachment" in hdrs_dl.get("Content-Disposition", "").lower()
    st_unpub, _, _ = http_req("/api/exams/student/EXM-2026-KHM-04/attachments/Khmer_Literature_Question_Matrix.pdf", headers=stu_hdr)
    assert st_unpub == 403, f"Unpublished attachment must return 403, got {st_unpub}"

    # 5. Live staff publish sync: Teacher creates -> Principal approves & publishes -> Student sees it -> Cleanup
    t_hdr = {"Authorization": "Bearer mock-jwt-token-teacher", "Content-Type": "application/json"}
    p_hdr = {"Authorization": "Bearer mock-jwt-token-principal", "Content-Type": "application/json"}
    st_c, _, body_c = http_req(
        "/api/exams",
        method="POST",
        headers=t_hdr,
        data=json.dumps({
            "title": "Biology E2E Live Sync Quiz",
            "exam_type": "class_test",
            "department_id": "science",
            "department_name": "Science Department",
            "subject_id": "subj-ap-bio",
            "subject_name": "Biology",
            "class_ids": ["cls-10a"],
            "class_names": ["Grade 10A"],
            "exam_date": "2026-11-28",
            "start_time": "14:00",
            "end_time": "15:00",
            "room_id": "room-202",
            "room_name": "Room 202 — Bio Wing",
            "submit_for_review": True,
        }).encode(),
    )
    assert st_c == 201, f"Staff create failed: {st_c} {body_c}"
    created_id = json.loads(body_c.decode("utf-8"))["data"]["id"]
    try:
        # Must NOT appear before Principal approval & publish
        st_pre, _, b_pre = http_req("/api/exams/student", headers=stu_hdr)
        assert created_id not in {e["id"] for e in json.loads(b_pre.decode("utf-8"))["exams"]}

        st_r, _, _ = http_req(f"/api/exams/{created_id}/review", method="POST", headers=p_hdr, data=json.dumps({"decision": "approve"}).encode())
        assert st_r == 200
        st_p, _, _ = http_req(f"/api/exams/{created_id}/publish", method="POST", headers=p_hdr, data=json.dumps({}).encode())
        assert st_p == 200

        st_post, _, b_post = http_req("/api/exams/student", headers=stu_hdr)
        assert created_id in {e["id"] for e in json.loads(b_post.decode("utf-8"))["exams"]}, "Published exam must appear immediately for student!"
    finally:
        # Remove test row directly so SQLite seed remains pristine
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DELETE FROM exam_student_results WHERE exam_id=?", (created_id,))
        conn.execute("DELETE FROM exam_audit_log WHERE exam_id=?", (created_id,))
        conn.execute("DELETE FROM exams WHERE id=?", (created_id,))
        conn.commit()
        conn.close()

    print("   -> Backend security, attachment & live staff sync tests passed!")


def test_playwright_ui():
    print("[2/3] Running Playwright Student Exam Calendar UI & responsive tests...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page = ctx.new_page()
        console_errs = []
        failed_reqs = []
        page.on("pageerror", lambda err: console_errs.append(str(err)))
        page.on("console", lambda msg: console_errs.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda res: failed_reqs.append((res.status, res.url)) if res.status >= 400 and "localhost" in res.url else None)

        page.add_init_script("""
            localStorage.setItem('ngis_token', 'mock-jwt-token-student');
            localStorage.setItem('ngis_active_portal', 'student');
            localStorage.setItem('ngis_session_mode', 'explicit');
            localStorage.setItem('ngis_user', JSON.stringify({id:'STU-2024-089',role:'student',portal:'student',firstName:'Nrinphouneta',lastName:'Hok',email:'student@ngis.edu.kh'}));
        """)

        page.goto(f"{BASE}/pages/student/student-exams.html", wait_until="networkidle")
        page.wait_for_selector(".exam-card", timeout=10000)
        page.wait_for_timeout(400)

        # Verify shell, hero strip, and zero legacy KPI bloat
        assert page.locator(".ngis-navbar").is_visible()
        assert page.locator("#sidebar").is_visible()
        assert page.locator("#heroBanner").is_visible()
        assert page.locator(".exams-kpi-card").count() == 0, "Legacy KPI cards must be removed!"
        assert "Exam Calendar" in page.inner_text(".exam-cal-title")
        assert page.locator(".exam-month-pill").count() == 12
        assert page.locator(".exam-month-pill.active").inner_text().strip() == "Nov"

        # Verify today circular highlight & Weekend / No examinations scheduled text
        today_num = page.locator("#examTodayRow .exam-date-num")
        assert today_num.count() == 1 and today_num.inner_text().strip() == "25"
        cal_text = page.inner_text("#examScheduleContainer")
        assert "Weekend" in cal_text
        assert "No examinations scheduled" in cal_text

        # Verify clean single-input search (no nested input boxes)
        assert page.locator(".exam-search-box input").count() == 1
        assert page.locator(".exam-search-box .exam-search-box").count() == 0

        # Screenshot top header bar + calendar AND scrolled to Today (Nov 25) pastel cards
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(ART_DIR, "student_exams_desktop.png"))
        page.locator("#examTodayRow").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(ART_DIR, "student_exams_desktop_cards.png"))

        # Test Department filter -> Chinese
        page.select_option("#examDeptFilter", "chinese")
        page.wait_for_timeout(250)
        assert page.locator(".exam-card").count() == 1
        assert "Chinese" in page.locator(".exam-card").first.inner_text()
        page.select_option("#examDeptFilter", "all")
        page.wait_for_timeout(250)

        # Test Subject, Type, Status filters & Search + Clear
        page.select_option("#examStatusFilter", "completed")
        page.wait_for_timeout(250)
        assert page.locator(".exam-card").count() >= 1
        assert "Completed" in page.locator(".exam-card").first.inner_text()
        page.select_option("#examStatusFilter", "all")
        page.wait_for_timeout(250)

        page.fill("#examSearchInput", "Physics")
        page.wait_for_timeout(200)
        assert page.locator(".exam-card").count() == 1
        page.click("#examSearchClearBtn")
        page.wait_for_timeout(200)
        assert page.locator(".exam-card").count() >= 7

        # Empty search state + Reset Filters
        page.fill("#examSearchInput", "xyz_no_exam_match")
        page.wait_for_timeout(200)
        assert page.locator('[data-empty-state="exams-filtered"]').is_visible()
        page.click("#examResetFiltersBtn")
        page.wait_for_timeout(250)
        assert page.locator(".exam-card").count() >= 7

        # Month switching (Jul 2026 -> Dec 2026 -> Today back to Nov)
        page.click('.exam-month-pill[data-month-index="6"]')
        page.wait_for_timeout(250)
        assert page.locator(".exam-month-pill.active").inner_text().strip() == "Jul"
        assert page.locator(".exam-card").count() >= 2
        page.click("#examTodayBtn")
        page.wait_for_timeout(300)
        assert page.locator(".exam-month-pill.active").inner_text().strip() == "Nov"

        # Verify cards are strictly view-only: clicking any card opens nothing
        first_card = page.locator(".exam-card").first
        assert first_card.get_attribute("role") is None
        assert first_card.get_attribute("tabindex") is None
        assert page.locator(".exam-card-arrow").count() == 0
        card_cursor = first_card.evaluate("el => getComputedStyle(el).cursor")
        assert card_cursor == "default", f"Expected view-only default cursor, got {card_cursor}"
        url_before = page.url
        first_card.click()
        page.wait_for_timeout(250)
        assert page.url == url_before
        assert page.locator("#examModalBackdrop").count() == 0
        assert page.locator('[role="dialog"]:visible').count() == 0

        assert not console_errs, f"Console/Page errors: {console_errs}"
        assert not failed_reqs, f"Failed network requests: {failed_reqs}"

        # Error + Retry state verification
        page.route("**/api/exams/student", lambda route: route.fulfill(status=500, body="Server Error"))
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#examRetryBtn", timeout=5000)
        page.unroute("**/api/exams/student")
        page.click("#examRetryBtn")
        page.wait_for_selector(".exam-card", timeout=8000)

        # Responsive sweeps: 1920px, 1024px, 768px, 375px, 320px
        for w, h in [(1920, 1080), (1024, 768), (768, 1024), (375, 812), (320, 568)]:
            page.set_viewport_size({"width": w, "height": h})
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(250)
            ov = page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert ov, f"Horizontal overflow at {w}x{h}!"

        # Mobile 375px checks: hamburger menu + >=44px touch targets + screenshot
        page.set_viewport_size({"width": 375, "height": 812})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(250)
        assert page.locator(".hamburger-btn:visible, .mobile-hamburger-btn:visible, .htb-hamburger:visible").count() >= 1
        today_box = page.locator("#examTodayBtn").bounding_box()
        assert today_box["height"] >= 44, f"Mobile Today button touch target < 44px: {today_box['height']}"
        page.screenshot(path=os.path.join(ART_DIR, "student_exams_mobile.png"))
        page.locator("#examTodayRow").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(ART_DIR, "student_exams_mobile_cards.png"))

        ctx.close()
        browser.close()
    print("   -> All Playwright Exam Calendar UI, modal, filter & responsive checks passed!")


if __name__ == "__main__":
    test_backend_security_and_data()
    test_playwright_ui()
    print("[SUCCESS] ALL STUDENT EXAM CALENDAR TESTS PASSED")
