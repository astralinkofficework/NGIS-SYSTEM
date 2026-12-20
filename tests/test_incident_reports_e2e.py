#!/usr/bin/env python3
"""Playwright E2E, responsiveness, status-badge, and layout verification for
Teacher & Principal Incident Reports & Timeline Workspace.
"""
import json
import pathlib
import struct
import sys
import tempfile
import uuid
import zlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BASE = "http://127.0.0.1:3000"
SHOT_DIR = pathlib.Path(
    r"C:\Users\oudom\.gemini\antigravity\brain\23705b24-0f18-487c-9234-192341f7c129\scratch"
)
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def _make_png(w=8, h=8):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x17\x6b\x45" * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


PNG_1X1 = _make_png()


INCIDENT_MODAL_VIEWPORTS = (
    (320, 740), (375, 812), (390, 844), (430, 932),
    (768, 900), (1024, 768), (1440, 900), (1920, 1080),
)


def verify_incident_modal_responsiveness(browser):
    """Render the live Create form at the required widths and assert geometry."""
    for width, height in INCIDENT_MODAL_VIEWPORTS:
        mobile = width <= 640
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=mobile,
            has_touch=mobile,
        )
        ctx.add_cookies([{
            "name": "ngis_actor", "value": "teacher@ngis.edu.kh", "url": BASE,
        }])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        try:
            page.goto(f"{BASE}/pages/teacher/teacher-incident-reports.html",
                      wait_until="networkidle", timeout=25000)
            page.wait_for_function("typeof window.NGISIncidentWorkspace === 'object'")
            if mobile:
                closed_state = page.evaluate("""() => {
                  const overlay = document.querySelector('#incCreateModal');
                  return !overlay.classList.contains('is-open') &&
                         getComputedStyle(overlay).display === 'none';
                }""")
                assert closed_state, f"{width}px closed mobile form intercepted the page"
            page.evaluate("window.NGISIncidentWorkspace.openCreateModal()")
            page.wait_for_function(
                "document.querySelector('#incCreateModal').classList.contains('is-visible')"
            )
            page.wait_for_timeout(280)
            box = page.evaluate("""() => {
              const overlay = document.querySelector('#incCreateModal');
              const card = overlay.querySelector('.inc-modal-card');
              const body = overlay.querySelector('.inc-modal-body');
              const rect = el => {
                const r = el.getBoundingClientRect();
                return {x:r.x, y:r.y, width:r.width, height:r.height,
                        right:r.right, bottom:r.bottom};
              };
              return {
                viewport:{width:innerWidth,height:innerHeight},
                overlay:rect(overlay), card:rect(card),
                radius:getComputedStyle(card).borderRadius,
                maxHeight:getComputedStyle(card).maxHeight,
                body:{clientHeight:body.clientHeight,scrollHeight:body.scrollHeight,
                      overflowY:getComputedStyle(body).overflowY},
                head:rect(overlay.querySelector('.inc-modal-head')),
                foot:rect(overlay.querySelector('.inc-modal-foot')),
                back:getComputedStyle(document.querySelector('#incCreateBackBtn')).display,
                close:getComputedStyle(document.querySelector('#incCreateCloseBtn')).display,
                inputHeight:document.querySelector('#incFieldTitle').getBoundingClientRect().height,
                inputFont:getComputedStyle(document.querySelector('#incFieldTitle')).fontSize,
                dock:document.querySelector('#ngisChipDock') &&
                     getComputedStyle(document.querySelector('#ngisChipDock')).display,
                locked:document.body.classList.contains('ngis-modal-open')
              };
            }""")
            card = box["card"]
            assert box["overlay"]["x"] <= 1 and box["overlay"]["y"] <= 1
            assert box["overlay"]["right"] >= width - 1
            assert box["overlay"]["bottom"] >= height - 1
            assert box["locked"], f"{width}px modal did not lock background scroll"
            assert box["inputHeight"] >= 43.5, f"{width}px input too short: {box['inputHeight']}"
            assert float(box["inputFont"].replace("px", "")) >= 16
            assert box["body"]["overflowY"] == "auto"
            if mobile:
                assert abs(card["x"]) <= 2 and card["right"] >= width - 2, (width, box)
                assert abs(card["y"]) <= 2 and card["bottom"] >= height - 2, (width, box)
                assert box["radius"] == "0px", (width, box["radius"])
                assert box["back"] != "none" and box["close"] == "none", (width, box)
                assert box["body"]["scrollHeight"] > box["body"]["clientHeight"]
                if box["dock"] is not None:
                    assert box["dock"] == "none", f"{width}px dock remained visible under modal"
            else:
                expected_width = min(720, width - 48)
                assert abs(card["width"] - expected_width) <= 2, (width, box)
                assert card["x"] >= 23 and width - card["right"] >= 23, (width, box)
                assert card["height"] <= height * 0.9 + 1, (width, box)
                assert box["radius"] == "16px", (width, box["radius"])
                assert box["back"] == "none" and box["close"] != "none", (width, box)

            # Scrolling the body must not move the stationary header/footer.
            before = (box["head"]["y"], box["foot"]["bottom"])
            page.locator("#incCreateModal .inc-modal-body").evaluate(
                "el => { el.scrollTop = el.scrollHeight; }"
            )
            after = page.evaluate("""() => [
              document.querySelector('#incCreateModal .inc-modal-head').getBoundingClientRect().y,
              document.querySelector('#incCreateModal .inc-modal-foot').getBoundingClientRect().bottom
            ]""")
            assert abs(after[0] - before[0]) <= 1 and abs(after[1] - before[1]) <= 1, (width, before, after)
            if mobile:
                page.evaluate("window.NGISIncidentWorkspace.closeCreateModal(true)")
                page.wait_for_timeout(280)
                restored = page.evaluate("""() => ({
                  closed: !document.querySelector('#incCreateModal').classList.contains('is-open'),
                  unlocked: !document.body.classList.contains('ngis-modal-open'),
                  dock: document.querySelector('#ngisChipDock') &&
                        getComputedStyle(document.querySelector('#ngisChipDock')).display
                })""")
                assert restored["closed"] and restored["unlocked"], (width, restored)
                if restored["dock"] is not None:
                    assert restored["dock"] != "none", f"{width}px dock did not restore after close"
            assert not errors, f"{width}px page errors: {errors}"
            print(f"  PASS Create modal geometry {width}x{height}")
        finally:
            try:
                page.evaluate("window.NGISIncidentWorkspace.closeCreateModal(true)")
                page.wait_for_timeout(280)
            except Exception:
                pass
            ctx.close()


def verify_mobile_keyboard_and_zoom(browser):
    """Exercise virtual-keyboard-sized viewport changes and browser zoom stress."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844},
                              is_mobile=True, has_touch=True)
    ctx.add_cookies([{
        "name": "ngis_actor", "value": "teacher@ngis.edu.kh", "url": BASE,
    }])
    page = ctx.new_page()
    try:
        page.goto(f"{BASE}/pages/teacher/teacher-incident-reports.html",
                  wait_until="networkidle", timeout=25000)
        page.wait_for_function("typeof window.NGISIncidentWorkspace === 'object'")
        page.evaluate("window.NGISIncidentWorkspace.openCreateModal()")
        page.wait_for_function(
            "document.querySelector('#incCreateModal').classList.contains('is-visible')"
        )
        page.locator("#incFieldDescription").focus()
        page.set_viewport_size({"width": 390, "height": 430})
        page.wait_for_function(
            "parseFloat(getComputedStyle(document.querySelector('#incCreateModal')).height) <= innerHeight + 1"
        )
        keyboard_box = page.evaluate("""() => {
          const overlay = document.querySelector('#incCreateModal');
          const card = overlay.querySelector('.inc-modal-card');
          const foot = overlay.querySelector('.inc-modal-foot').getBoundingClientRect();
          const body = overlay.querySelector('.inc-modal-body');
          return {height:innerHeight, overlay:overlay.getBoundingClientRect().height,
                  card:card.getBoundingClientRect().height, footBottom:foot.bottom,
                  bodyHeight:body.clientHeight, bodyScroll:body.scrollHeight,
                  active:document.activeElement.id};
        }""")
        assert keyboard_box["overlay"] <= 431 and keyboard_box["footBottom"] <= 431, keyboard_box
        assert keyboard_box["bodyScroll"] > keyboard_box["bodyHeight"], keyboard_box
        assert keyboard_box["active"] == "incFieldDescription", keyboard_box

        # CSS zoom is used as a browser-zoom stress proxy: the panel must stay
        # within the visual viewport and must not create page-level overflow.
        page.evaluate("document.documentElement.style.zoom = '125%'")
        zoom_box = page.evaluate("""() => {
          const r=document.querySelector('#incCreateModal .inc-modal-card').getBoundingClientRect();
          return {width:innerWidth,height:innerHeight,left:r.left,right:r.right,top:r.top,bottom:r.bottom,
                  scrollWidth:document.documentElement.scrollWidth,clientWidth:document.documentElement.clientWidth};
        }""")
        assert zoom_box["left"] >= -1 and zoom_box["right"] <= zoom_box["width"] + 1, zoom_box
        assert zoom_box["scrollWidth"] <= zoom_box["clientWidth"] + 2, zoom_box
        print("  PASS mobile visual-viewport keyboard and 125% zoom stress")
    finally:
        ctx.close()


def main():
    tmp_png = SHOT_DIR / "_test_attachment.png"
    tmp_png.write_bytes(PNG_1X1)
    created_title = f"E2E Lab Hazard {uuid.uuid4().hex[:6]}"
    created_id = None

    exe = pathlib.Path(r"C:\Users\oudom\AppData\Local\ms-playwright\chromium-1228\chrome-win64\chrome.exe")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(exe) if exe.exists() else None)
        try:
            verify_incident_modal_responsiveness(browser)
            verify_mobile_keyboard_and_zoom(browser)

            # ── 1. TEACHER PORTAL (DESKTOP 1440x900) ──────────────────────────
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

            page.goto(f"{BASE}/pages/teacher/teacher-incident-reports.html", wait_until="networkidle", timeout=25000)
            page.wait_for_selector(".inc-card", timeout=10000)

            # Verify sidebar link under COMMUNICATION
            sidebar_txt = page.locator("#sidebar").inner_text()
            assert "Incident Reports" in sidebar_txt, "Missing Incident Reports in Teacher sidebar"

            # Verify single H1 & no auto-selection & full-width timeline
            h1_count = page.locator("h1").count()
            assert h1_count == 1, f"Expected 1 h1, found {h1_count}"
            assert not page.locator("#incSplitLayout").evaluate("el => el.classList.contains('has-selection')"), "Detail panel must be closed by default"
            assert page.locator("#incDetailPane").evaluate("el => getComputedStyle(el).display === 'none'"), "Detail pane must be hidden by default"

            timeline_w = page.locator("#incTimelineContainer").bounding_box()["width"]
            split_w = page.locator("#incSplitLayout").bounding_box()["width"]
            assert timeline_w >= split_w * 0.98, f"Default timeline not full width: {timeline_w} vs {split_w}"

            # Verify chronological date groups are rendered. Persisted demo data
            # can predate the current browser date, so do not require a Today group.
            groups = page.locator(".inc-date-group-title").all_inner_texts()
            assert groups and all(group.strip() for group in groups), f"Missing date groups: {groups}"
            assert len(groups) == len(set(groups)), f"Duplicate date groups: {groups}"
            page.screenshot(path=str(SHOT_DIR / "teacher_default_desktop.png"))

            # Verify toolbar was removed (user request) and timeline still lists all cards
            assert page.locator(".inc-toolbar").count() == 0, "Toolbar must stay removed from teacher page"
            assert page.locator(".inc-card").count() >= 3, "Timeline should list all seed cards without filters"

            # Verify card click -> 60% / 40% split + detail panel content + close restores 100%
            page.locator(".inc-card").first.click()
            page.wait_for_timeout(320)
            assert page.locator("#incSplitLayout").evaluate("el => el.classList.contains('has-selection')")
            assert page.locator("#incDetailPane").evaluate("el => getComputedStyle(el).display !== 'none'")
            tl_split_w = page.locator("#incTimelineContainer").bounding_box()["width"]
            dp_split_w = page.locator("#incDetailPane").bounding_box()["width"]
            assert 0.55 <= (tl_split_w / split_w) <= 0.65, f"Timeline split width ratio unexpected: {tl_split_w / split_w}"
            assert 0.35 <= (dp_split_w / split_w) <= 0.45, f"Detail split width ratio unexpected: {dp_split_w / split_w}"
            page.screenshot(path=str(SHOT_DIR / "teacher_selected_desktop.png"))

            page.click("#incDetailCloseBtn")
            page.wait_for_timeout(320)
            assert not page.locator("#incSplitLayout").evaluate("el => el.classList.contains('has-selection')")
            assert page.locator("#incDetailPane").evaluate("el => getComputedStyle(el).display === 'none'")

            # Verify Create Report Modal + 5-second Undo restores draft + re-submit persists
            page.click("#btnCreateIncidentReport")
            page.wait_for_timeout(280)
            assert page.locator("#incCreateModal").evaluate("el => el.classList.contains('is-open')")
            page.wait_for_function("!document.getElementById('incCreateSubmitBtn').disabled")
            page.screenshot(path=str(SHOT_DIR / "teacher_create_modal.png"))

            # Pristine Cancel closes cleanly, restores focus, and a rapid reopen
            # cannot be hidden by the previous close timer.
            page.click("#incCreateCancelBtn")
            page.wait_for_timeout(40)
            page.evaluate("window.NGISIncidentWorkspace.openCreateModal()")
            page.wait_for_timeout(300)
            assert page.locator("#incCreateModal").evaluate("el => el.classList.contains('is-visible')"), "Rapid reopen lost the modal"
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            assert not page.locator("#incCreateModal").evaluate("el => el.classList.contains('is-open')"), "Escape did not close a pristine report"
            assert page.evaluate("document.activeElement.id") == "btnCreateIncidentReport", "Focus was not restored after close"

            # Reopen for validation/submission; a rejected discard must preserve
            # the current title and keep the form open.
            page.click("#btnCreateIncidentReport")
            page.wait_for_timeout(280)
            page.fill("#incFieldTitle", created_title)
            has_confirm = page.evaluate("!!(window.NGIS_UX && typeof window.NGIS_UX.confirm === 'function')")
            assert has_confirm, "Shared unsaved-change confirmation is unavailable"
            page.evaluate("window.__qaOriginalConfirm = window.NGIS_UX.confirm; window.NGIS_UX.confirm = () => Promise.resolve(false)")
            page.click("#incCreateCancelBtn")
            page.wait_for_timeout(120)
            assert page.locator("#incCreateModal").evaluate("el => el.classList.contains('is-open')"), "Rejected discard closed the report form"
            assert page.input_value("#incFieldTitle") == created_title, "Rejected discard lost entered text"
            page.evaluate("window.NGIS_UX.confirm = window.__qaOriginalConfirm; delete window.__qaOriginalConfirm")

            # Validation reports actionable errors without discarding the draft.
            page.click("#incCreateSubmitBtn")
            assert page.locator("#incCreateError").is_visible(), "Missing description did not trigger validation"
            assert "at least 10 characters" in page.locator("#incCreateErrorText").inner_text()
            assert page.input_value("#incFieldTitle") == created_title
            page.screenshot(path=str(SHOT_DIR / "teacher_create_modal_validation.png"))

            page.select_option("#incFieldCategory", "safety_security")
            page.select_option("#incFieldPriority", "urgent")
            page.fill("#incFieldInvolved", "Grade 10A")
            page.fill("#incFieldDescription", "E2E verified safety concern with attachment and undo test.")
            page.set_input_files("#incAttachmentInput", str(tmp_png))
            page.wait_for_timeout(150)
            assert page.locator("#incStagedFilesList .inc-att-row").count() == 1

            page.click("#incCreateSubmitBtn")
            page.wait_for_selector("#ngisUndoStack .ngis-undo-toast", timeout=8000)
            assert created_title in page.locator("#incTimelineContainer").inner_text()
            page.screenshot(path=str(SHOT_DIR / "teacher_undo_toast.png"))

            # Click Undo within 5s window -> withdraws & restores draft in modal
            page.click("#ngisUndoStack .ngis-undo-btn")
            page.wait_for_timeout(450)
            assert page.locator("#incCreateModal").evaluate("el => el.classList.contains('is-open')"), "Undo must reopen Create Report modal with restored draft"
            assert page.input_value("#incFieldTitle") == created_title, "Draft title not restored on Undo"
            assert page.locator("#incStagedFilesList .inc-att-row").count() == 1, "Staged attachment not restored on Undo"

            # Re-submit cleanly for Principal review
            page.click("#incCreateSubmitBtn")
            page.wait_for_selector("#ngisUndoStack .ngis-undo-toast", timeout=8000)
            page.wait_for_timeout(350)
            created_id = page.locator(".inc-card", has_text=created_title).first.get_attribute("data-report-id")
            assert created_id, "Newly submitted card ID missing"

            # Reload Teacher page and verify persistence
            page.reload(wait_until="networkidle", timeout=25000)
            page.wait_for_selector(".inc-card", timeout=10000)
            assert created_title in page.locator("#incTimelineContainer").inner_text()

            # Check no horizontal overflow on Desktop
            h_over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert h_over <= 2, f"Teacher desktop horizontal overflow: {h_over}"
            assert not errors, f"Teacher desktop JS errors: {errors}"
            ctx.close()

            # ── 2. PRINCIPAL PORTAL (DESKTOP 1440x900) ────────────────────────
            ctx_p = browser.new_context(viewport={"width": 1440, "height": 900})
            ppage = ctx_p.new_page()
            perrors = []
            ppage.on("pageerror", lambda e: perrors.append(f"pageerror: {e}"))

            ppage.goto(f"{BASE}/pages/principal/principal-incident-reports.html", wait_until="networkidle", timeout=25000)
            ppage.wait_for_selector(".inc-card", timeout=10000)
            assert "Incident Reports" in ppage.locator("#sidebar").inner_text()
            assert created_title in ppage.locator("#incTimelineContainer").inner_text()

            # Open newly submitted report in Principal detail panel
            ppage.locator(".inc-card", has_text=created_title).first.click()
            ppage.wait_for_timeout(350)
            assert ppage.locator("#incDetailPane .inc-att-row").count() == 1

            # Acknowledge -> Start Review -> Send Response -> Resolve
            ppage.click("#incBtnAcknowledge")
            ppage.wait_for_timeout(350)
            ppage.click("#incBtnStartReview")
            ppage.wait_for_timeout(350)
            ppage.fill("#incPrincipalResponseInput", "Thank you for reporting immediately. Facilities & Security dispatched.")
            ppage.click("#incBtnSendResponse")
            ppage.wait_for_timeout(350)
            ppage.click("#incBtnResolve")
            ppage.wait_for_timeout(350)

            detail_txt = ppage.locator("#incDetailPane").inner_text()
            assert "Resolved" in detail_txt
            assert "Report submitted" in detail_txt
            assert "Principal acknowledged" in detail_txt
            assert "Review started" in detail_txt
            assert "Principal response added" in detail_txt
            assert "Report resolved" in detail_txt
            ppage.screenshot(path=str(SHOT_DIR / "principal_resolved_desktop.png"))
            assert not perrors, f"Principal desktop JS errors: {perrors}"
            ctx_p.close()

            # ── 3. TABLET (768x1024) & MOBILE (390x844) RESPONSIVENESS ───────
            for label, vp in (("tablet", {"width": 768, "height": 1024}), ("mobile", {"width": 390, "height": 844})):
                ctx_m = browser.new_context(
                    viewport=vp, is_mobile=(label == "mobile"), has_touch=(label == "mobile")
                )
                mp = ctx_m.new_page()
                mp.goto(f"{BASE}/pages/teacher/teacher-incident-reports.html", wait_until="networkidle", timeout=25000)
                mp.wait_for_selector(".inc-card", timeout=10000)

                over = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                assert over <= 2, f"{label} horizontal overflow: {over}"

                # Hamburger visible and functional
                ham = mp.locator('button[data-action="toggle-sidebar"]:visible').first
                assert ham.is_visible(), f"{label} hamburger menu not visible"

                # Open full-screen detail view and test Back button
                mp.locator(".inc-card").first.click()
                mp.wait_for_timeout(300)
                assert mp.locator("#incDetailBackBtn").is_visible(), f"{label} detail Back button must be visible"
                mp.screenshot(path=str(SHOT_DIR / f"teacher_{label}_detail.png"))
                mp.click("#incDetailBackBtn")
                mp.wait_for_timeout(300)
                assert not mp.locator("#incSplitLayout").evaluate("el => el.classList.contains('has-selection')")
                mp.screenshot(path=str(SHOT_DIR / f"teacher_{label}_timeline.png"))

                if label == "mobile":
                    create = mp.locator("#btnCreateIncidentReport")
                    assert create.is_visible(), "Mobile Create Report action is not reachable"
                    create.click()
                    mp.wait_for_timeout(300)
                    assert mp.locator("#incCreateModal .inc-modal-card").evaluate(
                        "el => getComputedStyle(el).borderRadius === '0px'"
                    ), "Mobile Create form is not full-screen"
                    assert mp.locator("#incCreateBackBtn").is_visible(), "Mobile form Back control missing"
                    assert not mp.locator("#incCreateCloseBtn").is_visible(), "Mobile form shows duplicate Close"
                    mp.click("#incCreateBackBtn")
                    mp.wait_for_timeout(300)
                    assert not mp.locator("#incCreateModal").evaluate("el => el.classList.contains('is-open')")

                # Tap hamburger to verify mobile drawer opens
                ham.click()
                mp.wait_for_timeout(250)
                assert mp.evaluate("document.body.classList.contains('sidebar-open') || document.querySelector('#sidebar.open, .sidebar.open') !== null"), f"{label} hamburger did not open sidebar"
                ctx_m.close()

            print("ALL PLAYWRIGHT E2E & RESPONSIVE CHECKS PASSED.")
        finally:
            browser.close()
            if tmp_png.exists():
                tmp_png.unlink()
            # Clean up E2E test record from DB
            if created_id:
                from incident_reports_api import _conn
                conn = _conn()
                try:
                    conn.execute("DELETE FROM incident_reports WHERE id=?", (created_id,))
                    conn.execute("DELETE FROM incident_notifications WHERE incident_id=?", (created_id,))
                    conn.commit()
                finally:
                    conn.close()


if __name__ == "__main__":
    main()
