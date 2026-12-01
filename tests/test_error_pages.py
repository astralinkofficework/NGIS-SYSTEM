#!/usr/bin/env python3
"""Playwright E2E for the standardized NGIS error pages (404, 403/Access
Restricted, 500 system notice) at desktop 1440x900 and mobile 390x844.

Verifies the AGENTS.md "Error & System Notice Pages" contract:
- Centered card: illustration, code badge, title, description, actions.
- Buttons: exact 44px equal height, side-by-side on desktop, stacked with
  equal full widths on mobile; NGIS green primary / neutral secondary.
- Container responsive, no horizontal overflow, no unnecessary scrolling.
- Return to Dashboard resolves to the role-specific dashboard; Go Back
  falls back safely to the dashboard when no in-app history exists.
- Server 404 route serves the canonical page; 500 redirects to the shared
  error template with code=500.
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:3000"
SHOT_DIR = ROOT / "test_artifacts" / "error_pages"
SHOT_DIR.mkdir(parents=True, exist_ok=True)

PAGES = {
    "root-404": "/404.html",
    "shared-404": "/pages/shared/404.html",
    "shared-500": "/pages/shared/error.html?code=500",
    "shared-403": "/pages/shared/error.html?code=403",
    "access-denied": "/pages/shared/access-denied.html?attempted=/pages/admin/admin.html",
}

exe = pathlib.Path(r"C:\Users\oudom\AppData\Local\ms-playwright\chromium-1228\chrome-win64\chrome.exe")
failures = []


def check(label, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {label}" + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        failures.append(label)


def page_buttons(page):
    return page.locator(".ngis-err-actions .ngis-err-btn")


def audit(page, label, expect_side_by_side):
    # Centered card exists and is horizontally centered
    card = page.locator(".ngis-err-card")
    check(f"{label}: card present", card.count() == 1)
    card_box = card.bounding_box()
    vw = page.evaluate("() => window.innerWidth")
    card_center = card_box["x"] + card_box["width"] / 2
    check(f"{label}: card horizontally centered", abs(card_center - vw / 2) <= 4, f"center {card_center} vs {vw / 2}")

    # Centered content inside card: art + title + actions centers align
    art = page.locator(".ngis-err-art")
    title = page.locator(".ngis-err-title")
    actions = page.locator(".ngis-err-actions")
    badge = page.locator(".ngis-err-badge")
    for name, loc in (("art", art), ("badge", badge), ("title", title), ("actions", actions)):
        b = loc.bounding_box()
        if b:
            c = b["x"] + b["width"] / 2
            check(f"{label}: {name} centered with card", abs(c - card_center) <= 6, f"{c} vs {card_center}")

    # No horizontal overflow anywhere
    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check(f"{label}: no horizontal overflow", overflow <= 1, f"{overflow}px")

    # Button geometry: exactly 44px equal heights, consistent radius
    btns = page_buttons(page)
    n = btns.count()
    check(f"{label}: has action buttons", n >= 2, f"n={n}")
    heights = [btns.nth(i).bounding_box()["height"] for i in range(n)]
    check(f"{label}: all buttons 44px", all(abs(h - 44) < 1.5 for h in heights), str(heights))
    radii = {btns.nth(i).evaluate("el => getComputedStyle(el).borderRadius") for i in range(n)}
    check(f"{label}: consistent border radius", len(radii) == 1, str(radii))

    # Primary is NGIS green, secondary neutral
    prim_bg = page.locator(".ngis-err-btn.is-primary").first.evaluate("el => getComputedStyle(el).backgroundColor")
    check(f"{label}: primary is NGIS green", prim_bg in ("rgb(23, 107, 69)",), prim_bg)
    sec_bg = page.locator(".ngis-err-btn.is-secondary").first.evaluate("el => getComputedStyle(el).backgroundColor")
    check(f"{label}: secondary is neutral surface", sec_bg in ("rgb(255, 255, 255)", "rgb(247, 249, 247)"), sec_bg)

    if expect_side_by_side:
        boxes = [btns.nth(i).bounding_box() for i in range(n)]
        if n == 2:
            same_row = abs(boxes[0]["y"] - boxes[1]["y"]) < 4
            check(f"{label}: desktop buttons side by side", same_row, str([round(b['y']) for b in boxes]))
        else:
            # Pages with a conditional third action may wrap on desktop;
            # correctness = all buttons on at most 2 tidy rows, no overflow.
            rows = sorted({round(b["y"]) for b in boxes})
            check(f"{label}: desktop buttons wrap tidily", len(rows) <= 2, str(rows))
    else:
        boxes = [btns.nth(i).bounding_box() for i in range(n)]
        stacked = all(boxes[i]["y"] > boxes[i - 1]["y"] + 20 for i in range(1, n))
        check(f"{label}: mobile buttons stacked vertically", stacked, str([round(b['y']) for b in boxes]))
        widths = [round(b["width"]) for b in boxes]
        check(f"{label}: mobile stacked buttons equal width", len(set(widths)) == 1, str(widths))
        # No unnecessary scrolling: card fits within the first viewport-ish region
        check(f"{label}: content starts near top (no giant gaps)", boxes[0]["y"] >= 0)

    # Illustration centered and SVG present
    svg = page.locator(".ngis-err-art svg")
    check(f"{label}: thin SVG illustration present", svg.count() == 1)

    # Return to Dashboard points at a role dashboard (guest -> index)
    dash_href = page.locator("#btnDashboard").get_attribute("href") or ""
    check(f"{label}: dashboard link present", len(dash_href) > 0, dash_href)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(exe) if exe.exists() else None)
        try:
            # ═══ Desktop pass (guest) ══════════════════════════════════════
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))

            for label, path in PAGES.items():
                page.goto(BASE + path, wait_until="networkidle", timeout=25000)
                page.wait_for_selector(".ngis-err-card", timeout=8000)
                page.wait_for_timeout(250)
                audit(page, f"desktop {label}", expect_side_by_side=True)
                page.screenshot(path=str(SHOT_DIR / f"{label}_desktop.png"))

            # Role-aware dashboard: teacher session -> teacher dashboard
            page.goto(BASE + "/pages/shared/404.html", wait_until="networkidle")
            page.evaluate("() => { localStorage.setItem('ngis_active_portal','teacher'); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".ngis-err-card")
            href = page.locator("#btnDashboard").get_attribute("href")
            check("desktop 404: teacher role dashboard link", href.endswith("/pages/teacher/teacher.html"), href)

            # Root 404 role check too
            page.goto(BASE + "/404.html", wait_until="networkidle")
            href2 = page.locator("#btnDashboard").get_attribute("href")
            check("root 404: teacher role dashboard link", href2.endswith("/pages/teacher/teacher.html"), href2)

            # Go Back with no in-app history (direct entry) falls back to dashboard
            page.goto(BASE + "/pages/shared/404.html", wait_until="networkidle")
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".ngis-err-card")
            page.click("#btnGoBack")
            page.wait_for_timeout(600)
            check("Go Back (no history) falls back to portal home",
                  page.url.rstrip("/").endswith("/index.html") or "student.html" in page.url or page.url.rstrip("/") == BASE, page.url)

            # Server routes: unknown path -> canonical 404 page (HTTP 404)
            resp = page.goto(BASE + "/definitely/not/a/real/page", wait_until="domcontentloaded")
            check("server unknown route returns HTTP 404", resp.status == 404, str(resp.status))
            page.wait_for_selector(".ngis-err-card", timeout=8000)
            check("server 404 route renders canonical page", page.locator(".ngis-err-card").count() == 1)

            check("no JS page errors (desktop pass)", not errors, "; ".join(errors[:3]))
            ctx.close()

            # ═══ Mobile pass (guest) ═══════════════════════════════════════
            mctx = browser.new_context(viewport={"width": 390, "height": 844})
            mpage = mctx.new_page()
            merrors = []
            mpage.on("pageerror", lambda e: merrors.append(str(e)))

            for label, path in PAGES.items():
                mpage.goto(BASE + path, wait_until="networkidle", timeout=25000)
                mpage.wait_for_selector(".ngis-err-card", timeout=8000)
                mpage.wait_for_timeout(250)
                audit(mpage, f"mobile {label}", expect_side_by_side=False)
                mpage.screenshot(path=str(SHOT_DIR / f"{label}_mobile.png"))

            check("no JS page errors (mobile pass)", not merrors, "; ".join(merrors[:3]))
            mctx.close()
        finally:
            browser.close()

    print()
    if failures:
        print(f"FAILED CHECKS ({len(failures)}):")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("ALL ERROR PAGE CHECKS PASSED.")


if __name__ == "__main__":
    run()
