import os
import json
import time
import io
import urllib.request
import urllib.error
from PIL import Image
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3000"
ART_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"


def http_req(path, method="GET", headers=None, data=None):
    req = urllib.request.Request(BASE + path, method=method, headers=headers or {}, data=data)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def make_test_pdf_bytes():
    img = Image.new("RGB", (600, 800), "#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PDF", resolution=100.0)
    return buf.getvalue()


def make_multipart(fields, file_field):
    boundary = "----NGISTestBoundary7e12"
    lines = []
    for k, v in fields.items():
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode())
        lines.append(f"{v}\r\n".encode())
    fname, mime, fbytes = file_field
    lines.append(f"--{boundary}\r\n".encode())
    lines.append(f'Content-Disposition: form-data; name="file"; filename="{fname}"\r\n'.encode())
    lines.append(f"Content-Type: {mime}\r\n\r\n".encode())
    lines.append(fbytes)
    lines.append(b"\r\n")
    lines.append(f"--{boundary}--\r\n".encode())
    return b"".join(lines), f"multipart/form-data; boundary={boundary}"


def test_security():
    print("[1/4] Running HTTP security & permission tests...")
    # Wait for server ready
    for _ in range(20):
        try:
            st, _, _ = http_req("/api/health")
            if st == 200:
                break
        except Exception:
            time.sleep(0.3)

    # 1. Unauthenticated checks -> 401
    for p in [
        "/api/student/academic-reports",
        "/api/academic/transcripts",
        "/api/academic/transcripts/view/tr_eng_sem1_0142",
        "/api/academic/transcripts/download/tr_eng_sem1_0142",
    ]:
        st, _, _ = http_req(p)
        assert st == 401, f"Expected 401 for unauthenticated {p}, got {st}"

    # 2. Referer spoofing without token -> MUST be 401
    st, _, _ = http_req(
        "/api/academic/transcripts",
        headers={"Referer": "http://localhost:3000/pages/student/student-grades.html"},
    )
    assert st == 401, f"Expected 401 when spoofing Referer without token, got {st}"

    # 3. Direct static upload URL -> MUST be 403
    st, _, _ = http_req("/assets/uploads/transcripts/ngis_eng_sem1_2026_0142.pdf")
    assert st == 403, f"Expected 403 for direct upload path, got {st}"

    # 4. Cross-student isolation -> 403
    stu_hdr = {"Authorization": "Bearer mock-jwt-token-student"}
    for p in [
        "/api/student/academic-reports?studentId=2026-STD-0144",
        "/api/academic/transcripts?studentId=2026-STD-0144",
        "/api/academic/transcripts/view/tr_eng_sem1_0144",
        "/api/academic/transcripts/download/tr_eng_sem1_0144",
    ]:
        st, _, _ = http_req(p, headers=stu_hdr)
        assert st == 403, f"Expected 403 for cross-student {p}, got {st}"

    # 5. Pending approval document isolation -> 403
    for p in [
        "/api/academic/transcripts/view/tr_eng_apr_pending_0142",
        "/api/academic/transcripts/download/tr_eng_apr_pending_0142",
    ]:
        st, _, _ = http_req(p, headers=stu_hdr)
        assert st == 403, f"Expected 403 for unpublished {p}, got {st}"

    st, _, body = http_req("/api/student/academic-reports", headers=stu_hdr)
    assert st == 200
    payload = json.loads(body.decode("utf-8"))
    ids = [r["id"] for r in payload["data"]]
    assert "tr_eng_apr_pending_0142" not in ids, "Pending document leaked to student list!"
    assert "tr_eng_sem1_0144" not in ids, "Other student document leaked to student list!"
    assert "tr_eng_sem1_0142" in ids

    # 6. Upload validation: student forbidden (403), invalid ext (400), fake pdf magic bytes (400)
    body_mp, ct_mp = make_multipart(
        {"studentId": "2026-STD-0142"}, ("bad.pdf", "application/pdf", b"not actually a pdf")
    )
    st, _, _ = http_req(
        "/api/academic/transcripts/upload",
        method="POST",
        headers={"Authorization": "Bearer mock-jwt-token-student", "Content-Type": ct_mp},
        data=body_mp,
    )
    assert st == 403, f"Expected 403 when student tries upload, got {st}"

    st, _, _ = http_req(
        "/api/academic/transcripts/upload",
        method="POST",
        headers={"Authorization": "Bearer mock-jwt-token-teacher", "Content-Type": ct_mp},
        data=body_mp,
    )
    assert st == 400, f"Expected 400 for fake PDF magic bytes, got {st}"

    body_exe, ct_exe = make_multipart(
        {"studentId": "2026-STD-0142"}, ("evil.exe", "application/octet-stream", b"MZ123456")
    )
    st, _, _ = http_req(
        "/api/academic/transcripts/upload",
        method="POST",
        headers={"Authorization": "Bearer mock-jwt-token-teacher", "Content-Type": ct_exe},
        data=body_exe,
    )
    assert st == 400, f"Expected 400 for .exe upload, got {st}"
    print("   -> All HTTP security tests passed!")


def test_playwright_e2e():
    print("[2/4] Running Playwright E2E Workflow & UI verification...")
    temp_pdf_path = os.path.join(ART_DIR, "scratch_test_report.pdf")
    with open(temp_pdf_path, "wb") as f:
        f.write(make_test_pdf_bytes())

    uploaded_id = None
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # --- Step A: Teacher uploads a new Monthly Report PDF ---
        ctx_t = browser.new_context(viewport={"width": 1440, "height": 900})
        page_t = ctx_t.new_page()
        page_t.add_init_script("""
            localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
            localStorage.setItem('ngis_active_portal', 'teacher');
            localStorage.setItem('ngis_session_mode', 'explicit');
            localStorage.setItem('ngis_user', JSON.stringify({id:'TCH-2024-042',role:'teacher',portal:'teacher',firstName:'Dr. Sarah',lastName:'Jenkins',email:'teacher@ngis.edu.kh'}));
        """)
        page_t.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle")
        page_t.evaluate("window.openUploadTranscriptModal('2026-STD-0142')")
        page_t.select_option("#selectUploadDepartment", "english")
        page_t.select_option("#selectUploadCategory", "monthly")
        page_t.fill("#inputUploadTitle", "May 2026 E2E Verification Report")
        page_t.set_input_files("#modalFileInput", temp_pdf_path)

        with page_t.expect_response(lambda r: "/api/academic/transcripts/upload" in r.url) as up_resp:
            page_t.click("#btnSubmitUpload")
        resp_val = up_resp.value
        assert resp_val.status == 201, f"Teacher upload failed with {resp_val.status}"
        up_json = resp_val.json()
        uploaded_id = up_json["data"]["id"]
        assert up_json["data"]["workflow"] == "pending_approval", "Teacher upload must start pending_approval"
        page_t.wait_for_timeout(1200)
        ctx_t.close()

        # Verify student still does NOT see uploaded_id before Principal approval
        st, _, body = http_req(
            "/api/student/academic-reports",
            headers={"Authorization": "Bearer mock-jwt-token-student"},
        )
        pre_ids = [r["id"] for r in json.loads(body.decode("utf-8"))["data"]]
        assert uploaded_id not in pre_ids, "Unapproved report leaked before Principal approval!"

        # --- Step B: Principal previews & approves uploaded report ---
        ctx_p = browser.new_context(viewport={"width": 1440, "height": 900})
        page_p = ctx_p.new_page()
        page_p.add_init_script("""
            localStorage.setItem('ngis_token', 'mock-jwt-token-principal');
            localStorage.setItem('ngis_active_portal', 'principal');
            localStorage.setItem('ngis_session_mode', 'explicit');
            localStorage.setItem('ngis_user', JSON.stringify({id:'PRN-2024-002',role:'principal',portal:'principal',firstName:'Dr. Ly',lastName:'Bunheng',email:'principal@ngis.edu.kh'}));
        """)
        page_p.goto(f"{BASE}/pages/principal/principal-reports.html", wait_until="networkidle")
        row_sel = f'tr[data-doc-id="transcript:{uploaded_id}"]'
        page_p.wait_for_selector(row_sel, timeout=5000)
        # Approve via button
        with page_p.expect_response(lambda r: "/api/principal/approvals/" in r.url and "/action" in r.url) as app_resp:
            page_p.click(f"{row_sel} .btn-doc-approve")
        assert app_resp.value.status == 200
        page_p.wait_for_timeout(400)
        ctx_p.close()

        # --- Step C: Student Portal full verification ---
        ctx_s = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page = ctx_s.new_page()
        console_errs = []
        failed_reqs = []
        page.on("pageerror", lambda err: console_errs.append(str(err)))
        page.on("console", lambda msg: console_errs.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda res: failed_reqs.append((res.status, res.url)) if res.status >= 400 else None)

        page.add_init_script("""
            localStorage.setItem('ngis_token', 'mock-jwt-token-student');
            localStorage.setItem('ngis_active_portal', 'student');
            localStorage.setItem('ngis_session_mode', 'explicit');
            localStorage.setItem('ngis_user', JSON.stringify({id:'STU-2024-089',role:'student',portal:'student',firstName:'Nrinphouneta',lastName:'Hok',email:'student@ngis.edu.kh'}));
        """)
        page.goto(f"{BASE}/pages/student/student-grades.html", wait_until="networkidle")
        page.wait_for_selector("#srPdfCanvas", timeout=10000)
        page.wait_for_timeout(600)

        # Ensure zero prohibited score/GPA strings and removed hero/kicker labels
        page_txt = page.inner_text("main")
        for forbidden in [
            "Projected GPA",
            "Dean's List",
            "Cumulative GPA",
            "Completed Units",
            "View and download your official academic report cards and evaluation documents.",
            "Official Document Viewer",
        ]:
            assert forbidden not in page_txt, f"Forbidden/removed UI found: {forbidden}"

        # Verify newly Principal-approved report is now visible in student library!
        assert page.locator(f'.sr-record-row[data-record-id="{uploaded_id}"]').count() == 1

        # Screenshot desktop default workspace after loading rich multi-page Semester 1 PDF
        page.click('.sr-record-row[data-record-id="tr_eng_sem1_0142"]')
        page.wait_for_selector("#srPdfCanvas", timeout=8000)
        page.wait_for_timeout(450)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        assert "Page 1 / 2" in page.inner_text("#srPageIndicator")
        page.screenshot(path=os.path.join(ART_DIR, "student_reports_desktop.png"))

        # Test multi-page PDF navigation on Semester 1 Report Card
        page.click("#srNextPageBtn")
        page.wait_for_timeout(400)
        assert "Page 2 / 2" in page.inner_text("#srPageIndicator")
        page.click("#srZoomInBtn")
        page.wait_for_timeout(250)
        page.click("#srFitWidthBtn")
        page.wait_for_timeout(250)

        # Test Download
        with page.expect_download() as dl_info:
            page.click("#srViewerDownloadBtn")
        dl = dl_info.value
        assert dl.suggested_filename.endswith(".pdf")

        # Test PNG Image report (Zoom & Pan check)
        page.click('.sr-record-row[data-record-id="tr_eng_mar_0142"]')
        page.wait_for_selector("#srReportImage", timeout=8000)
        page.wait_for_timeout(350)
        img_nat_w = page.evaluate("document.getElementById('srReportImage').naturalWidth")
        assert img_nat_w > 500, f"Image naturalWidth unexpected: {img_nat_w}"
        page.click("#srZoomInBtn")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(ART_DIR, "student_reports_png_viewer.png"))

        # Test Fullscreen
        page.click("#srViewerFullscreenBtn")
        page.wait_for_timeout(250)
        assert "is-fullscreen" in (page.get_attribute("#srViewerPanel", "class") or "")
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        assert "is-fullscreen" not in (page.get_attribute("#srViewerPanel", "class") or "")

        # Test Category Filters
        page.click('.sr-filter-pill[data-category="semester"]')
        page.wait_for_timeout(350)
        assert page.locator(".sr-record-row").count() >= 2
        page.click('.sr-filter-pill[data-category="annual"]')
        page.wait_for_timeout(350)
        assert page.locator(".sr-record-row").count() >= 1
        page.click('.sr-filter-pill[data-category="all"]')
        page.wait_for_timeout(350)

        # Ensure hero department dropdown was removed
        assert page.locator("#heroDeptSelect, .sr-hero-dept-wrap").count() == 0, "Hero department selector should be removed"

        # Test Empty Search State
        page.fill("#srSearchInput", "nonexistent_xyz_999")
        page.wait_for_timeout(450)
        assert "No academic report has been published for this period." in page.inner_text("#srRecordsList")
        page.fill("#srSearchInput", "")
        page.wait_for_timeout(450)

        # Test URL-driven department parameter support (?dept=chinese -> return to default)
        page.goto(f"{BASE}/pages/student/student-grades.html?dept=chinese", wait_until="networkidle")
        page.wait_for_timeout(450)
        assert "Chinese Language" in page.inner_text("#infoDepartment")
        assert "Level 2B" in page.inner_text("#infoGradeClass")
        page.goto(f"{BASE}/pages/student/student-grades.html", wait_until="networkidle")
        page.wait_for_selector("#srPdfCanvas", timeout=8000)
        page.wait_for_timeout(450)

        # Test Sidebar Collapse adaptation & zero horizontal overflow
        sidebar_toggle = page.locator('[data-action="toggle-sidebar"]').first
        if sidebar_toggle.is_visible():
            sidebar_toggle.click()
            page.wait_for_timeout(300)
            ov_coll = page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert ov_coll, "Horizontal overflow after collapsing sidebar!"
            page.screenshot(path=os.path.join(ART_DIR, "student_reports_sidebar_collapsed.png"))
            sidebar_toggle.click()
            page.wait_for_timeout(300)

        # Verify zero real console errors or failed requests before intentional 500 mock
        assert not console_errs, f"Console/Page errors detected: {console_errs}"
        assert not failed_reqs, f"Unexpected HTTP >=400 responses: {failed_reqs}"

        # Test Document Load Error + Retry State
        page.route("**/api/academic/transcripts/view/*", lambda route: route.fulfill(status=500, body="Server error"))
        page.click('.sr-record-row[data-record-id="tr_eng_sem1_0142"]')
        page.wait_for_selector('[data-viewer-state="error"]', timeout=5000)
        assert "This document could not be loaded. Please try again." in page.inner_text("#srCanvasStage")
        page.unroute("**/api/academic/transcripts/view/*")
        page.click("#retryDocBtn")
        page.wait_for_selector("#srPdfCanvas", timeout=8000)

        # Tablet viewport check (768x1024)
        page.set_viewport_size({"width": 768, "height": 1024})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(350)
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), "Tablet overflow!"
        page.screenshot(path=os.path.join(ART_DIR, "student_reports_tablet.png"))

        # Mobile viewport check (375x812) + Back to Records + Hamburger
        page.set_viewport_size({"width": 375, "height": 812})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(350)
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), "Mobile 375 overflow!"
        vis_hamburgers = page.locator(".hamburger-btn:visible, .mobile-hamburger-btn:visible, .htb-hamburger:visible")
        assert vis_hamburgers.count() >= 1, "Mobile hamburger not visible!"
        page.screenshot(path=os.path.join(ART_DIR, "student_reports_mobile_list.png"))

        # Test clicking mobile hamburger opens sidebar drawer
        vis_hamburgers.first.click()
        page.wait_for_timeout(300)
        assert page.evaluate("!!document.querySelector('#sidebar.open, .sidebar.open')"), "Mobile sidebar drawer did not open!"
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)

        page.click('.sr-record-row[data-record-id="tr_eng_sem1_0142"]')
        page.wait_for_selector("#srViewerPanel.is-mobile-open #srPdfCanvas", timeout=8000)
        page.wait_for_timeout(350)
        assert page.is_visible("#srMobileBackBtn"), "Mobile Back to Records button not visible!"
        page.screenshot(path=os.path.join(ART_DIR, "student_reports_mobile_viewer.png"))
        page.click("#srMobileBackBtn")
        page.wait_for_timeout(250)

        # Ultra-narrow 320px check
        page.set_viewport_size({"width": 320, "height": 568})
        page.wait_for_timeout(300)
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), "Mobile 320 overflow!"
        ctx_s.close()
        browser.close()

    # Clean up temporary upload + scratch PDF
    if uploaded_id:
        http_req(
            f"/api/academic/transcripts/{uploaded_id}",
            method="DELETE",
            headers={"Authorization": "Bearer mock-jwt-token-admin"},
        )
    if os.path.exists(temp_pdf_path):
        os.remove(temp_pdf_path)

    print("   -> All Playwright E2E, responsive, workflow & UI checks passed with 0 errors!")


if __name__ == "__main__":
    test_security()
    test_playwright_e2e()
    print("[SUCCESS] ALL ACADEMIC REPORTS TESTS PASSED")
