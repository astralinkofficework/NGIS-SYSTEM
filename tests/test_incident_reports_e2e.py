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


def main():
    tmp_png = SHOT_DIR / "_test_attachment.png"
    tmp_png.write_bytes(PNG_1X1)
    created_title = f"E2E Lab Hazard {uuid.uuid4().hex[:6]}"
    created_id = None

    exe = pathlib.Path(r"C:\Users\oudom\AppData\Local\ms-playwright\chromium-1228\chrome-win64\chrome.exe")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(exe) if exe.exists() else None)
        try:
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

            # Verify date groups (Today, Yesterday, etc.)
            groups = page.locator(".inc-date-group-title").all_inner_texts()
            assert "Today" in groups, f"Expected Today group, got {groups}"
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
            page.screenshot(path=str(SHOT_DIR / "teacher_create_modal.png"))

            page.fill("#incFieldTitle", created_title)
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
                ctx_m = browser.new_context(viewport=vp)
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
