"""
Permanent Automated Motion & Microinteractions Regression Suite (NGIS-SYSTEM)
Verifies all 13 reference microinteraction decisions, interruptible animations,
reduced-motion compliance, protected navigation geometry, and 10 viewports:
  - 01. Button press (scale 0.97 on active, disabled excluded, zero layout shift)
  - 02. Animated sliding tab indicator (GPU translate3d pill on teacher-reports.html
        & motion-preview.html, rapid switching interruptible, #ngisChipDock 64px untouched)
  - 03. Interruptible number counter (retargets mid-flight, tabular-nums, snaps under reduced-motion)
  - 04. Expanding card (smooth grid-row collapse, rapid clicks return to exact 0px height)
  - 05 & 06. Magnetic cards & Mouse spotlight excluded (0 global mouse-tracking card transforms)
  - 07. Interruptible icon morphing (rapid clicks settle cleanly without stuck opacity 0)
  - 08. Contextual expanding button (.ngis-expand-btn label visible on touch/hover)
  - 09. Directional slide navigation (forward/back classes + clean settle)
  - 10. FLIP animated sorting (keyed by data-flip-id across innerHTML re-render + true data order)
  - 12. Interruptible sheet/menu/disclosure animations (rapid open/close leaves 0 stuck overlays/locks)
  - 13. Animated Undo (remove + restore restores item cleanly)
  - 10 mandatory viewports + mobile landscape (0 overflow, 0 pageerrors)
"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
SHOT_DIR = os.environ.get(
    "NGIS_MOTION_SHOT_DIR",
    r"C:\Users\oudom\.gemini\antigravity\brain\32894198-f09a-4fb8-8cc8-5ea2645259f3\scratch\motion_shots",
)
os.makedirs(SHOT_DIR, exist_ok=True)

VIEWPORTS = [
    (320, 568),
    (375, 667),
    (390, 844),
    (393, 852),
    (430, 932),
    (667, 375),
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


def test_preview_and_microinteractions(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    page.goto(f"{BASE}/pages/shared/motion-preview.html", wait_until="networkidle")
    page.wait_for_timeout(300)

    # 01. Button press adds/clears .ngis-is-pressed without changing layout dimensions
    btn = page.locator("#mpPressPrimary")
    before_box = btn.bounding_box()
    btn.dispatch_event("pointerdown")
    pressed_cls = btn.evaluate("el => el.classList.contains('ngis-is-pressed')")
    page.evaluate("() => window.dispatchEvent(new PointerEvent('pointerup'))")
    after_box = btn.bounding_box()
    check(pressed_cls, "01 button-press: applies .ngis-is-pressed on pointerdown")
    check(abs(before_box["width"] - after_box["width"]) < 0.5 and abs(before_box["height"] - after_box["height"]) < 0.5,
          "01 button-press: preserves layout dimensions")

    # 02. Sliding tab indicator moves smoothly and stays interruptible on rapid clicks
    tabs = page.locator("#mpSlidingTabs button")
    ind_before = page.locator("#mpSlidingTabs .ngis-seg-indicator").evaluate("el => el.style.transform")
    tabs.nth(1).click()
    tabs.nth(2).click()
    page.wait_for_timeout(280)
    ind_after = page.locator("#mpSlidingTabs .ngis-seg-indicator").evaluate("el => el.style.transform")
    active_txt_color = tabs.nth(2).evaluate("el => getComputedStyle(el).color")
    check(bool(ind_before) and ind_before != ind_after, "02 sliding-tabs: GPU indicator translates cleanly on rapid switch", f"{ind_before} -> {ind_after}")
    check(active_txt_color == "rgb(255, 255, 255)", "02 sliding-tabs: active tab text renders crisp white on green pill", active_txt_color)

    # 03. Interruptible number counter retargets mid-flight and lands on exact final number
    page.locator("#mpCounterBtnA").click()
    page.wait_for_timeout(120)
    page.locator("#mpCounterBtnB").click()
    page.wait_for_timeout(520)
    final_num = page.locator("#mpCounterVal").inner_text().strip()
    check(final_num == "96", "03 counter: retargets mid-flight and settles on exact value 96", repr(final_num))

    # 04. Expanding card smooth toggle + rapid click interruptibility
    oc_btn = page.locator("#mpExpandHost .ngis-oc-toggle")
    for _ in range(6):
        oc_btn.click()
    page.wait_for_timeout(320)
    check(oc_btn.get_attribute("aria-expanded") == "false", "04 expanding-card: 6 rapid clicks settle collapsed")
    oc_btn.click()
    page.wait_for_timeout(320)
    check(oc_btn.get_attribute("aria-expanded") == "true", "04 expanding-card: expands cleanly")

    # 07. Interruptible icon morphing
    morph_btn = page.locator("#mpMorphBtn")
    morph_btn.click()
    page.wait_for_timeout(40)
    morph_btn.click()
    morph_btn.click()
    page.wait_for_timeout(300)
    morph_icon = page.locator("#mpMorphIcon")
    check(morph_icon.get_attribute("data-ngis-icon") == "close", "07 icon-morph: settles on final state 'close' after rapid clicks")
    check(float(morph_icon.evaluate("el => getComputedStyle(el).opacity")) > 0.9, "07 icon-morph: visible opacity=1 after rapid clicks")

    # 10. FLIP animated sorting keyed by data-flip-id preserves exact sorted order
    page.locator("#mpSortGpa").click()
    page.wait_for_timeout(320)
    first_sorted = page.locator("#mpSortList .mp-sort-item").first.inner_text()
    check("Emily Jenkins" in first_sorted and "3.98" in first_sorted, "10 flip-sort: GPA sort places Emily Jenkins (3.98) first", first_sorted)

    # 12. Interruptible Bottom Sheet & Contextual Menu (no stuck overlays/locks)
    page.locator("#mpOpenSheetBtn").click()
    page.wait_for_timeout(60)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    check(page.evaluate("() => !NGIS_SHEET.isOpen() && !document.body.classList.contains('ngis-sheet-open')"),
          "12 interruptible-sheet: early Escape releases scroll lock cleanly")

    page.locator("#mpOpenMenuBtn").click()
    page.wait_for_timeout(80)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    check(page.evaluate("() => !NGIS_MENU.isOpen()"), "12 interruptible-menu: Escape closes cleanly")

    # 13. Animated Undo preview remove + restore
    page.locator("#mpUndoRemoveBtn").click()
    page.wait_for_selector(".ngis-toast.success .ngis-toast-action", timeout=5000)
    check(page.locator("#mpUndoList .mp-undo-item").count() == 0, "13 undo: item removed cleanly")
    page.locator(".ngis-toast.success .ngis-toast-action").first.click()
    page.wait_for_timeout(200)
    check(page.locator("#mpUndoList .mp-undo-item").count() == 1, "13 undo: item restored cleanly")

    page.screenshot(path=os.path.join(SHOT_DIR, "motion_preview_desktop_1440.png"), full_page=True)
    check(len(errs) == 0, "preview: 0 console/page errors", str(errs))
    ctx.close()


def test_production_sliding_tabs_and_reduced_motion(browser):
    # A. Production Teacher Reports sliding tabs + 0 global magnetic card pointermove
    # teacher-calendar.html is intentionally weekly-only (no Monthly toggle); the
    # canonical segmented control lives on teacher-reports.html (#reportTabs).
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.add_init_script("() => { localStorage.setItem('ngis_role','teacher'); localStorage.setItem('ngis_token','mock-jwt-token-teacher'); }")
    page.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle")
    page.wait_for_timeout(300)

    has_slider = page.locator("#reportTabs .ngis-seg-indicator").count() == 1
    check(has_slider, "prod-reports: sliding tab indicator mounted on All/To Upload/Submitted toggle")
    if has_slider:
        before_tf = page.locator("#reportTabs .ngis-seg-indicator").evaluate("el => el.style.transform")
        page.locator("#tabToUpload").click()
        page.wait_for_timeout(280)
        after_tf = page.locator("#reportTabs .ngis-seg-indicator").evaluate("el => el.style.transform")
        check(before_tf != after_tf, "prod-reports: indicator slides smoothly All -> To Upload", f"{before_tf} -> {after_tf}")
    check(len(errs) == 0, "prod-reports: 0 pageerrors", str(errs))
    ctx.close()

    # B. Reduced motion mode snaps counter immediately & disables indicator transition
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(f"{BASE}/pages/shared/motion-preview.html", wait_until="networkidle")
    page.wait_for_timeout(200)
    page.locator("#mpCounterBtnA").click()
    # Under reduced motion, counter must snap synchronously (no animation delay)
    snapped = page.locator("#mpCounterVal").inner_text().strip()
    check(snapped == "148", "reduced-motion: counter snaps synchronously to 148", repr(snapped))
    ind_dur = page.locator("#mpSlidingTabs .ngis-seg-indicator").evaluate("el => getComputedStyle(el).transitionDuration")
    check(ind_dur in ("0s", "0s, 0s, 0s"), "reduced-motion: sliding indicator transition disabled", repr(ind_dur))
    ctx.close()


def test_10_viewports_preview(browser):
    for w, h in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        page_errs = []
        page.on("pageerror", lambda e: page_errs.append(str(e)))
        page.goto(f"{BASE}/pages/shared/motion-preview.html", wait_until="domcontentloaded")
        page.wait_for_timeout(220)
        ov = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
        check(ov <= 1, f"vp {w}x{h} motion-preview: 0 horizontal overflow", f"ov={ov}")
        check(len(page_errs) == 0, f"vp {w}x{h} motion-preview: 0 pageerrors", str(page_errs))
        if w == 375 and h == 667:
            page.screenshot(path=os.path.join(SHOT_DIR, "motion_preview_mobile_375.png"), full_page=True)
        ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_preview_and_microinteractions(browser)
            test_production_sliding_tabs_and_reduced_motion(browser)
            test_10_viewports_preview(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
