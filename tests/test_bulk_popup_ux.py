#!/usr/bin/env python3
"""Playwright E2E for the Bulk Upload popup UX fixes (teacher-reports.html).

Covers the 5 spec areas:
  1. Popup scroll locking  — background page frozen with position preserved,
     wheel/touch scroll works inside popup, scroll chaining contained,
     original page scroll position restored on close; header/steps/footer
     stay visible while only content/table scrolls.
  2. Student search dropdown — width matches input, max-height 240px,
     left-aligned, flips up when insufficient space below, one at a time,
     no horizontal overflow / layout shift.
  3. Resolve action — thin SVG circle-alert icon at 18px with accessible
     tooltip "Resolve duplicate"; all row action icons consistently 18px.
  4. Responsive — centered popup, max-height 90dvh desktop, full-screen
     mobile, no horizontal overflow.
  5. Global — NGIS_MODAL_LOCK shared helper wired (layout.js) and used by
     the wizard instead of raw body overflow toggles.

Desktop (1440x900) + tablet (768x1024) + mobile (390x844).
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from tests.test_bulk_wizard_redesign import build_zip, row_for  # noqa: E402

BASE = "http://127.0.0.1:3000"
SHOT_DIR = ROOT / "test_artifacts" / "bulk_popup_ux"
SHOT_DIR.mkdir(parents=True, exist_ok=True)
EXE = pathlib.Path(r"C:\Users\oudom\AppData\Local\ms-playwright\chromium-1228\chrome-win64\chrome.exe")


def main():
    zip_path = build_zip()
    failures = []

    def check(label, cond, detail=""):
        status = "PASS" if cond else "FAIL"
        print(f"[{status}] {label}" + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(label)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(EXE) if EXE.exists() else None)
        try:
            # ═══════════════ DESKTOP 1440x760 (short enough that the page overflows
            # ─ so background scroll-lock + restore can be genuinely exercised) ═══════════════
            VH = 700
            ctx = browser.new_context(viewport={"width": 1440, "height": VH})
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("dialog", lambda d: d.accept())

            page.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle", timeout=30000)
            page.wait_for_selector("#btnBulkUpload", timeout=10000)
            assert not errors, f"Page JS errors: {errors}"

            # Wait for lazy content until the page actually overflows, then scroll
            y0 = 0
            for _ in range(12):
                page.evaluate("window.scrollTo(0, 4000)")
                page.wait_for_timeout(400)
                y0 = page.evaluate("window.scrollY")
                if y0 > 100:
                    break
            check("Background page is scrollable for restore test", y0 > 100, f"y0={y0}")

            # Scroll the background page to a known position, then open popup
            page.click("#btnBulkUpload")
            page.wait_for_selector("#bulkWizardOverlay.bw-open", timeout=5000)
            page.wait_for_timeout(300)

            # ── §1a Background scroll lock (shared helper engaged) ──
            body_pos = page.evaluate("getComputedStyle(document.body).position")
            check("Body scroll locked via position:fixed (NGIS_MODAL_LOCK)", body_pos == "fixed", body_pos)
            has_class = page.evaluate("document.body.classList.contains('ngis-modal-open') && document.documentElement.classList.contains('ngis-modal-open')")
            check("ngis-modal-open class on html+body", bool(has_class))
            body_top = page.evaluate("document.body.style.top")
            saved_y = page.evaluate("window.NGIS_MODAL_LOCK && window.NGIS_MODAL_LOCK._saved ? window.NGIS_MODAL_LOCK._saved.y : null")
            check("Scroll position preserved in body top offset",
                  saved_y is not None and body_top == f"-{int(saved_y)}px" and saved_y > 50,
                  f"top={body_top} saved={saved_y} (y0={y0}; click auto-scroll may shift)")
            check("NGIS_MODAL_LOCK helper exists (global shared component)",
                  page.evaluate("typeof window.NGIS_MODAL_LOCK === 'object'"))

            # ── §1b Wheel scroll inside popup works; background stays frozen ──
            page.set_input_files("#bwZipInput", str(zip_path))
            # Poll until the wizard validates the ZIP (lazy page-load can race)
            enabled = False
            for _ in range(12):
                page.wait_for_timeout(400)
                if page.locator("#bwContinueBtn").is_enabled():
                    enabled = True
                    break
            dbg = page.evaluate("""() => ({
                err: document.getElementById('bwStep1Error') ? document.getElementById('bwStep1Error').textContent : null,
                card: document.getElementById('bwFileCard') ? document.getElementById('bwFileCard').className : null,
                fname: document.getElementById('bwFileName') ? document.getElementById('bwFileName').textContent : null,
                dzHidden: document.getElementById('bwDropzone') ? document.getElementById('bwDropzone').className : null
            })""")
            print("   [dbg zip state]", dbg)
            check("Continue enabled after ZIP selection", enabled)
            page.click("#bwContinueBtn")
            page.wait_for_selector("#bwStep3:not(.hidden)", timeout=45000)
            page.wait_for_timeout(500)

            # Wheel over the review table
            page.locator(".bw-review-scroll").hover()
            page.mouse.wheel(0, 700)
            page.wait_for_timeout(300)
            review_top = page.evaluate("document.querySelector('.bw-review-scroll').scrollTop")
            check("Wheel scroll works inside popup table", review_top > 100, f"scrollTop={review_top}")
            win_y = page.evaluate("window.scrollY")
            body_top2 = page.evaluate("document.body.style.top")
            check("Background page still frozen after inner scroll", win_y == 0 and body_top2 == f"-{int(saved_y)}px", f"scrollY={win_y} top={body_top2}")

            # ── §1c Header / steps / footer stay visible; only content scrolls ──
            vh = VH
            hdr = page.locator(".bw-header").bounding_box()
            steps = page.locator("#bwStepsInd").bounding_box()
            foot = page.locator("#bwReviewFooterBtns").bounding_box()
            check("Header visible & pinned at top", hdr["y"] >= 0 and hdr["y"] < 80, hdr["y"])
            check("Progress steps visible below header", steps["y"] >= hdr["y"] + hdr["height"] - 2 and steps["y"] < 160, steps["y"])
            check("Footer visible & pinned near bottom", foot["y"] + foot["height"] > VH - 130, foot["y"])
            check("Footer below scrolled table area (not overlapped)", foot["y"] >= hdr["y"] + hdr["height"])

            # ── §1d Scroll chaining contained ──
            ob = page.evaluate("getComputedStyle(document.querySelector('.bw-body')).overscrollBehavior")
            check("bw-body overscroll-behavior: contain", ob == "contain", ob)
            ob2 = page.evaluate("getComputedStyle(document.querySelector('.bw-review-scroll')).overscrollBehavior")
            check("bw-review-scroll overscroll-behavior: contain", ob2 == "contain", ob2)

            # ── §4a Desktop geometry: centered, max-height 90dvh ──
            card = page.locator("#bwCard").bounding_box()
            check("Card max-height <= 90dvh", card["height"] <= 0.91 * vh, card["height"])
            check("Card horizontally centered", abs((card["x"] + card["width"] / 2) - 720) < 20, card["x"])
            check("Card vertically centered-ish", abs((card["y"] + card["height"] / 2) - vh / 2) < vh * 0.25, card["y"])

            # ── §3 Resolve icon (duplicate row) + 18px action icons ──
            dup_row = page.locator("#bwReviewBody tr.bw-row", has=page.locator(".bw-resolve-btn"))
            n_dup = dup_row.count()
            if n_dup:
                btn = dup_row.first.locator(".bw-resolve-btn")
                check("Resolve button has no text (icon-only)", len(btn.inner_text().strip()) == 0, repr(btn.inner_text()))
                check("Accessible tooltip = 'Resolve duplicate report' (aria-label)",
                      btn.get_attribute("aria-label") == "Resolve duplicate report", btn.get_attribute("aria-label"))
                check("Resolve icon is the swap/replace glyph",
                      btn.locator('svg[data-icon-key="swapHorizontal"], svg.ngis-svg-icon path[d^="M8 3 4 7"]').count() > 0
                      or btn.evaluate("el => el.innerHTML.indexOf('M8 3 4 7') >= 0"),
                      btn.evaluate("el => el.innerHTML.slice(0, 120)"))
                resolve_color = btn.evaluate("el => getComputedStyle(el).color")
                check("Resolve icon uses NGIS green accent", resolve_color in ("rgb(23, 107, 69)", "#176B45"), resolve_color)
                icon_box = btn.locator("svg").bounding_box()
                check("Resolve icon rendered ~18px", icon_box and 14 <= icon_box["width"] <= 22, icon_box)
            else:
                check("At least one duplicate row present for icon test", False, "no duplicate rows in this env")
            prev_svg = page.evaluate("document.querySelector('.bw-file-preview-btn svg') ? document.querySelector('.bw-file-preview-btn svg').getBoundingClientRect().width : 0")
            check("Preview action icon ~18px", 14 <= prev_svg <= 22, prev_svg)
            edit_svg = page.evaluate("document.querySelector('.bw-edit-btn svg') ? document.querySelector('.bw-edit-btn svg').getBoundingClientRect().width : 0")
            check("Edit action icon ~18px", 14 <= edit_svg <= 22, edit_svg)

            # ── §2 Dropdown: width match, 240px cap, one at a time, flip-up ──
            elena_row = row_for(page, "Elena Seng.pdf")
            elena_row.locator(".bw-edit-btn").click()
            page.wait_for_timeout(300)
            dd = page.locator("#bwAssignDd")
            check("Dropdown open for row editor", dd.count() == 1)
            inp = page.locator(".bw-assign-input")
            # Allow icon hydration to settle; ResizeObserver keeps the dd glued to the input.
            # Compare with offsetWidth (unscaled layout box): the global hover system
            # applies a 1.01 scale to hovered rows, inflating bounding boxes.
            dw = iw = None
            for _ in range(12):
                page.wait_for_timeout(150)
                iw = page.evaluate("document.querySelector('.bw-assign-input').offsetWidth")
                dw = dd.bounding_box()["width"]
                if abs(dw - iw) <= 1.5:
                    break
            check("Dropdown width matches input width", dw is not None and abs(dw - iw) <= 2, f"input={iw} dd={dw}")
            dd_max = page.evaluate("getComputedStyle(document.getElementById('bwAssignDd')).maxHeight")
            check("Dropdown max-height 240px", dd_max == "240px", dd_max)
            dd_left = dd.bounding_box()["x"]
            check("Dropdown not overflowing viewport left/right", 0 <= dd_left and dd_left + dw <= 1440, f"left={dd_left} w={dw}")
            ob3 = page.evaluate("getComputedStyle(document.getElementById('bwAssignDd')).overscrollBehavior")
            check("Dropdown overscroll-behavior: contain", ob3 == "contain", ob3)
            # Text alignment: option name/meta left-aligned
            opt_txt = dd.locator(".bw-dd-opt").first.bounding_box()
            check("Dropdown option left-aligned with dropdown edge", abs(opt_txt["x"] - dd_left) < 14, f"{opt_txt['x']} vs {dd_left}")

            # Only one dropdown at a time: open editor on a second row
            sophea = row_for(page, "Sophea Chan.pdf")
            if sophea.count():
                sophea.locator(".bw-edit-btn").click()
                page.wait_for_timeout(300)
                check("Only one dropdown open at a time", page.locator("#bwAssignDd").count() == 1)
                page.locator(".bw-assign-picker .bw-icon-btn").first.click()
                page.wait_for_timeout(250)

            # Flip-up: scroll review pane so the open editor sits near viewport bottom
            page.evaluate("document.querySelector('.bw-review-scroll').scrollTop = document.querySelector('.bw-review-scroll').scrollHeight")
            page.wait_for_timeout(250)
            if page.locator(".bw-assign-input").count() == 0:
                row_for(page, "Totally Unknown.pdf").locator(".bw-edit-btn").click()
                page.wait_for_timeout(300)
            in_box = page.locator(".bw-assign-input").bounding_box()
            dd_box = page.locator("#bwAssignDd").bounding_box()
            if in_box and dd_box:
                space_below = VH - (in_box["y"] + in_box["height"])
                flipped = dd_box["y"] < in_box["y"]
                check("Dropdown flips up when insufficient space below",
                      flipped if space_below < 250 else True,
                      f"inputY={in_box['y']} ddY={dd_box['y']} spaceBelow={space_below}")
                check("Flipped dropdown stays inside viewport", dd_box["y"] >= 0 and dd_box["y"] + dd_box["height"] <= VH, dd_box)

            # ── §1e Close popup → scroll position restored ──
            page.locator(".bw-assign-picker .bw-icon-btn").first.click()
            page.wait_for_timeout(200)
            page.click(".bw-close-btn")
            page.wait_for_timeout(500)
            body_pos2 = page.evaluate("getComputedStyle(document.body).position")
            check("Body position restored after close", body_pos2 == "static", body_pos2)
            restored_y = page.evaluate("window.scrollY")
            check("Page scroll position restored", abs(restored_y - saved_y) < 5, f"restored={restored_y} expected={saved_y}")
            class_gone = page.evaluate("!document.body.classList.contains('ngis-modal-open') && !document.documentElement.classList.contains('ngis-modal-open')")
            check("ngis-modal-open classes removed", bool(class_gone))
            page.screenshot(path=str(SHOT_DIR / "desktop_after_close.png"))
            ctx.close()

            # ═══════════════ TABLET 768x1024 (full-screen <=1023px) ═══════════════
            ctx2 = browser.new_context(viewport={"width": 768, "height": 1024})
            pg2 = ctx2.new_page()
            pg2.on("dialog", lambda d: d.accept())
            pg2.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle", timeout=30000)
            pg2.wait_for_selector("#btnBulkUpload", timeout=10000)
            pg2.evaluate("window.scrollTo(0, 300)")
            pg2.click("#btnBulkUpload")
            pg2.wait_for_selector("#bulkWizardOverlay.bw-open", timeout=5000)
            pg2.wait_for_timeout(300)
            c2 = pg2.locator("#bwCard").bounding_box()
            check("Tablet: popup is full-screen", c2["width"] >= 766 and c2["height"] >= 1020, f"{c2['width']}x{c2['height']}")
            check("Tablet: no horizontal overflow",
                  pg2.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"))
            h2 = pg2.locator(".bw-header").bounding_box()
            check("Tablet: header pinned", h2["y"] >= 0 and h2["y"] < 80, h2["y"])
            pg2.screenshot(path=str(SHOT_DIR / "tablet_fullscreen.png"))
            ctx2.close()

            # ═══════════════ MOBILE 390x844 (full wizard workflow) ═══════════════
            ctx3 = browser.new_context(viewport={"width": 390, "height": 844})
            pg3 = ctx3.new_page()
            pg3.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
            pg3.on("dialog", lambda d: d.accept())
            pg3.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle", timeout=30000)
            pg3.wait_for_selector("#btnBulkUpload", timeout=10000)
            pg3.evaluate("window.scrollTo(0, 500)")
            pg3.click("#btnBulkUpload")
            pg3.wait_for_selector("#bulkWizardOverlay.bw-open", timeout=5000)
            pg3.wait_for_timeout(300)
            c3 = pg3.locator("#bwCard").bounding_box()
            check("Mobile: popup is full-screen", c3["width"] >= 388 and c3["height"] >= 840, f"{c3['width']}x{c3['height']}")
            check("Mobile: no horizontal overflow",
                  pg3.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"),
                  pg3.evaluate("document.documentElement.scrollWidth"))
            pg3.set_input_files("#bwZipInput", str(zip_path))
            pg3.wait_for_timeout(250)
            pg3.click("#bwContinueBtn")
            pg3.wait_for_selector("#bwStep3:not(.hidden)", timeout=45000)
            pg3.wait_for_timeout(500)
            f3 = pg3.locator("#bwReviewFooterBtns").bounding_box()
            check("Mobile: footer pinned at bottom", f3["y"] + f3["height"] >= 840 - 60, f3["y"])
            # Scroll the review card list via wheel (emulates touch drag assertions via scrollTop)
            pg3.locator(".bw-review-scroll").hover()
            pg3.mouse.wheel(0, 400)
            pg3.wait_for_timeout(300)
            m_top = pg3.evaluate("document.querySelector('.bw-review-scroll').scrollTop")
            check("Mobile: inner scrolling works", m_top > 50, m_top)
            m_y = pg3.evaluate("window.scrollY")
            check("Mobile: background scroll locked", m_y == 0, m_y)
            check("Mobile: no JS errors", not errors, errors[:3])
            pg3.screenshot(path=str(SHOT_DIR / "mobile_review.png"))
            ctx3.close()
        finally:
            browser.close()

    print()
    if failures:
        print(f"FAILED CHECKS ({len(failures)}):")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("ALL BULK POPUP UX CHECKS PASSED.")


if __name__ == "__main__":
    main()
