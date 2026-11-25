import os
import json
import time
import urllib.request
import urllib.error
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


def test_backend_permissions():
    print("[1/3] Running Lost & Found backend permissions & privacy tests...")
    for _ in range(20):
        try:
            st, _, _ = http_req("/api/health")
            if st == 200:
                break
        except Exception:
            time.sleep(0.3)

    # 1. Direct JSON file blocked
    st, _, _ = http_req("/data/lost_found.json")
    assert st == 403, f"Expected 403 for /data/lost_found.json, got {st}"

    # 2. Student GET even with ?role=admin spoofing must still strip private fields!
    stu_hdr = {"Authorization": "Bearer mock-jwt-token-student"}
    st, _, body = http_req("/api/lost-found?role=admin&userId=ADM-2024-001", headers=stu_hdr)
    assert st == 200
    rows = json.loads(body.decode("utf-8"))["data"]
    assert len(rows) > 0
    forbidden_keys = {"privateDetails", "claims", "auditLog", "reporterId", "reporterName", "reporterGrade", "reporterRole", "contactMethod"}
    for r in rows:
        leaked = forbidden_keys.intersection(r.keys())
        assert not leaked, f"Sensitive fields leaked to student: {leaked}"

    first_id = rows[0]["id"]
    st, _, item_body = http_req(f"/api/lost-found/{first_id}?role=admin", headers=stu_hdr)
    assert st == 200
    item_data = json.loads(item_body.decode("utf-8"))["data"]
    assert not forbidden_keys.intersection(item_data.keys()), "Sensitive fields leaked in detail endpoint!"

    # 3. Student mutations / claims / return / smart matches / upload MUST fail with 403
    mut_hdr = {"Authorization": "Bearer mock-jwt-token-student", "Content-Type": "application/json"}
    blocked_calls = [
        ("POST", "/api/lost-found", json.dumps({"type": "lost", "title": "X", "description": "Y", "location": "Z"}).encode()),
        ("PUT", f"/api/lost-found/{first_id}", json.dumps({"status": "returned"}).encode()),
        ("DELETE", f"/api/lost-found/{first_id}", None),
        ("POST", f"/api/lost-found/{first_id}/claim", json.dumps({"proofDescription": "mine"}).encode()),
        ("PUT", f"/api/lost-found/{first_id}/claims/1", json.dumps({"status": "approved"}).encode()),
        ("POST", f"/api/lost-found/{first_id}/return", json.dumps({}).encode()),
        ("GET", f"/api/lost-found/{first_id}/matches", None),
        ("POST", "/api/lost-found/upload", json.dumps({"image": ""}).encode()),
    ]
    for method, path, payload in blocked_calls:
        st, _, _ = http_req(path, method=method, headers=mut_hdr, data=payload)
        assert st == 403, f"Expected 403 for student {method} {path}, got {st}"
        st_anon, _, _ = http_req(path, method=method, headers={"Content-Type": "application/json"}, data=payload)
        assert st_anon == 401, f"Expected 401 for unauthenticated {method} {path}, got {st_anon}"

    # 4. Authorized staff GET retains full management fields
    staff_hdr = {"Authorization": "Bearer mock-jwt-token-staff"}
    st, _, staff_body = http_req("/api/lost-found", headers=staff_hdr)
    assert st == 200
    staff_rows = json.loads(staff_body.decode("utf-8"))["data"]
    assert any("reporterName" in r for r in staff_rows), "Staff should retain management reporterName field"

    print("   -> Backend security & privacy checks passed!")


def test_playwright_ui():
    print("[2/3] Running Playwright Lost & Found UI, popup, filter & responsive verification...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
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
        page.goto(f"{BASE}/pages/student/student-lost-found.html", wait_until="networkidle")
        page.wait_for_selector(".lf-card", timeout=10000)
        page.wait_for_timeout(400)

        # Check removed UI & prohibited strings
        body_txt = page.inner_text("main")
        for removed in [
            "Browse published lost and found belongings across NGIS campuses.",
            "I Believe This Is Mine",
            "Mark as Recovered",
            "Smart Matches",
            "Private Evidence Check",
            "My Reports",
            "Staff Moderation",
            "Report an Item",
            "I Found This",
            "Claim Item",
        ]:
            assert removed not in body_txt, f"Removed UI text still found: {removed}"

        # Check neutral placeholder exists for photo-less items (no Unsplash stock fallbacks)
        assert page.locator(".lf-photo-placeholder").count() >= 1, "Expected neutral placeholder for items without photo!"

        page.screenshot(path=os.path.join(ART_DIR, "lf_desktop.png"))

        # Open a Found item popup & verify specs
        page.click('.lf-tab-btn[data-type="found"]')
        page.wait_for_timeout(250)
        assert page.locator(".lf-card").count() >= 1
        page.locator(".lf-card").first.click()
        page.wait_for_selector("#detailModal.is-open", timeout=4000)
        page.wait_for_timeout(250)

        dlg_box = page.locator(".lf-detail-dialog").bounding_box()
        assert dlg_box["width"] <= 850.5, f"Popup exceeded 850px: {dlg_box['width']}"
        dlg_txt = page.inner_text("#detailModal").lower()
        assert "found item" in dlg_txt
        assert "collection location" in dlg_txt
        assert "collection instructions" in dlg_txt
        # Strictly one footer action button: Close
        footer_btns = page.locator(".lf-dialog-footer button")
        assert footer_btns.count() == 1 and footer_btns.first.inner_text().strip() == "Close"
        page.screenshot(path=os.path.join(ART_DIR, "lf_modal_found.png"))

        # Test Close button
        page.click("#lfDialogCloseBtn")
        page.wait_for_timeout(260)
        assert not page.locator("#detailModal").is_visible()

        # Switch to Lost items & verify consistent popup size + X close
        page.click('.lf-tab-btn[data-type="lost"]')
        page.wait_for_timeout(250)
        page.locator(".lf-card").first.click()
        page.wait_for_selector("#detailModal.is-open", timeout=4000)
        page.wait_for_timeout(250)
        lost_box = page.locator(".lf-detail-dialog").bounding_box()
        assert abs(lost_box["height"] - dlg_box["height"]) < 2, f"Inconsistent dialog height: {lost_box['height']} vs {dlg_box['height']}"
        lost_txt = page.inner_text("#detailModal").lower()
        assert "lost item" in lost_txt
        assert "last seen location" in lost_txt
        assert "return instructions" in lost_txt
        page.screenshot(path=os.path.join(ART_DIR, "lf_modal_lost.png"))

        # Test X close
        page.click("#lfDialogCloseX")
        page.wait_for_timeout(260)
        assert not page.locator("#detailModal").is_visible()

        # Test Escape key close
        page.locator(".lf-card").first.click()
        page.wait_for_selector("#detailModal.is-open", timeout=4000)
        page.keyboard.press("Escape")
        page.wait_for_timeout(260)
        assert not page.locator("#detailModal").is_visible()

        # Test backdrop click close
        page.locator(".lf-card").first.click()
        page.wait_for_selector("#detailModal.is-open", timeout=4000)
        page.mouse.click(10, 10)
        page.wait_for_timeout(260)
        assert not page.locator("#detailModal").is_visible()

        # Test EVERY published item popup across pagination pages (uniform height & width <= 850px)
        page.click('.lf-tab-btn[data-type="all"]')
        page.wait_for_timeout(250)
        tested_items = 0
        while True:
            cards = page.locator(".lf-card")
            count = cards.count()
            for idx in range(count):
                cards.nth(idx).click()
                page.wait_for_selector("#detailModal.is-open", timeout=4000)
                page.wait_for_timeout(240)
                box = page.locator(".lf-detail-dialog").bounding_box()
                assert box["width"] <= 850.5, f"Item popup width exceeded 850px: {box['width']}"
                assert abs(box["height"] - dlg_box["height"]) < 2, f"Non-uniform height: {box['height']} vs {dlg_box['height']}"
                assert page.locator(".lf-dialog-footer button").count() == 1
                tested_items += 1
                page.click("#lfDialogCloseX")
                page.wait_for_timeout(210)
            next_btn = page.locator('.lf-page-btn:has-text("Next")')
            if next_btn.count() and not next_btn.is_disabled():
                next_btn.click()
                page.wait_for_timeout(200)
            else:
                break
        assert tested_items >= 15, f"Expected all published items tested, got {tested_items}"
        first_page_btn = page.locator('.lf-page-btn[data-page="1"]').first
        if first_page_btn.count():
            first_page_btn.click()
            page.wait_for_timeout(150)

        # Test search, campus, category, and list/grid views
        page.click('.lf-tab-btn[data-type="all"]')
        page.fill("#lfSearchInput", "Calculator")
        page.wait_for_timeout(200)
        assert page.locator(".lf-card").count() >= 1
        page.click("#lfClearSearchBtn")
        page.wait_for_timeout(150)

        page.select_option("#lfCampusSelect", "Sensok")
        page.select_option("#lfCategorySelect", "electronics")
        page.wait_for_timeout(200)
        page.click("#lfViewListBtn")
        page.wait_for_timeout(150)
        assert page.locator(".lf-card.is-list-row").count() >= 1
        page.click("#lfViewGridBtn")
        page.select_option("#lfCampusSelect", "all")
        page.select_option("#lfCategorySelect", "all")
        page.wait_for_timeout(200)

        # Tablet & Mobile responsiveness
        for w, h in [(768, 1024), (375, 812), (320, 568)]:
            page.set_viewport_size({"width": w, "height": h})
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(250)
            ov = page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert ov, f"Horizontal overflow at {w}x{h}!"

        # Mobile single-column popup check at 375x812
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(250)
        assert page.locator(".hamburger-btn:visible, .mobile-hamburger-btn:visible, .htb-hamburger:visible").count() >= 1
        page.locator(".lf-card").first.click()
        page.wait_for_selector("#detailModal.is-open", timeout=4000)
        page.wait_for_timeout(250)
        mob_box = page.locator(".lf-detail-dialog").bounding_box()
        assert mob_box["width"] <= 355, f"Mobile dialog exceeded viewport padding: {mob_box['width']}"
        page.screenshot(path=os.path.join(ART_DIR, "lf_mobile_modal.png"))
        page.click("#lfDialogCloseBtn")
        page.wait_for_timeout(250)

        assert not console_errs, f"Console/Page errors: {console_errs}"
        assert not failed_reqs, f"Failed local requests: {failed_reqs}"
        ctx.close()
        browser.close()
    print("   -> All Playwright UI, modal, filter & responsive checks passed!")


if __name__ == "__main__":
    test_backend_permissions()
    test_playwright_ui()
    print("[SUCCESS] ALL LOST & FOUND TESTS PASSED")
