"""Probe: NGIS Global Offline Page (AGENTS.md "Global Offline Page").

Covers:
  1. Responsive layout at 320/375/390/430/768/1024/1440/1920 (portrait) and
     390x844 landscape — no horizontal overflow, no clipped buttons.
  2. Retry / Check Connection states via ?ngis-sim (dev-only hook).
  3. Connection-restored transition (sim=online).
  4. REAL service-worker offline navigation: with the SW active and the
     context offline, a failed navigation must serve the precached
     /pages/shared/offline.html; going back online must recover.

Run: python tests/probe_offline_page.py  (dev server on 127.0.0.1:3000)
"""
import asyncio
import sys

from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:3000"
OFFLINE_URL = BASE + "/pages/shared/offline.html"
WIDTHS = [320, 375, 390, 430, 768, 1024, 1440, 1920]

failures = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failures.append(f"{name} {detail}")
        print(f"  FAIL  {name} {detail}")


async def layout_sweep(browser):
    print("\n[1] Responsive layout sweep")
    for width in WIDTHS:
        height = 800 if width >= 768 else 844
        page = await browser.new_page(viewport={"width": width, "height": height})
        await page.goto(f"{OFFLINE_URL}?ngis-sim=offline")
        await page.wait_for_timeout(900)
        overflow = await page.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"w={width}: no horizontal overflow (delta={overflow}px)", overflow <= 0)
        visible = await page.evaluate("""() => {
            const els = [document.getElementById('btnRetry'),
                         document.getElementById('btnCheck'),
                         document.querySelector('.offline-title'),
                         document.querySelector('.offline-art')];
            return els.every(el => el && (() => {
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0 && r.bottom <= innerHeight + 40 && r.top >= 0;
            })());
        }""")
        check(f"w={width}: art/title/buttons visible & in viewport", visible)
        msg_gone = await page.evaluate("!document.querySelector('.offline-message')")
        check(f"w={width}: supporting message removed (approved revision)", msg_gone)
        btn_h = await page.evaluate(
            "getComputedStyle(document.getElementById('btnRetry')).height")
        check(f"w={width}: button height 48px", btn_h == "48px", f"got {btn_h}")
        if width < 768:
            stacked = await page.evaluate(
                "getComputedStyle(document.querySelector('.offline-actions')).flexDirection")
            check(f"w={width}: buttons stacked vertically", stacked == "column", stacked)
        else:
            row = await page.evaluate(
                "getComputedStyle(document.querySelector('.offline-actions')).flexDirection")
            check(f"w={width}: buttons side-by-side", row == "row", row)
        await page.screenshot(path=f"scratch/offline_w{width}.png")
        await page.close()

    # Landscape mobile
    page = await browser.new_page(viewport={"width": 844, "height": 390})
    await page.goto(f"{OFFLINE_URL}?ngis-sim=offline")
    await page.wait_for_timeout(900)
    overflow = await page.evaluate(
        "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("landscape 844x390: no horizontal overflow", overflow <= 0, f"delta={overflow}px")
    reachable = await page.evaluate(
        "['btnRetry','btnCheck'].every(id => document.getElementById(id).getBoundingClientRect().height >= 44)")
    check("landscape 844x390: both buttons >= 44px tall", reachable)
    await page.screenshot(path="scratch/offline_landscape.png")
    await page.close()


async def interaction_states(browser):
    print("\n[2] Interaction states (simulated, dev-only hook)")

    page = await browser.new_page(viewport={"width": 1280, "height": 800})
    await page.goto(f"{OFFLINE_URL}?ngis-sim=offline")
    await page.wait_for_timeout(400)

    await page.click("#btnRetry")
    try:
        await page.wait_for_function(
            "document.getElementById('retryLabel').textContent === 'Retrying...'", timeout=2000)
        check("Try Again shows 'Retrying...'", True)
    except Exception:
        check("Try Again shows 'Retrying...'", False)
    try:
        await page.wait_for_function(
            "document.getElementById('feedback').textContent.includes('Still unable to connect')",
            timeout=10000)
        check("Retry failure shows inline 'Still unable to connect.'", True)
    except Exception:
        check("Retry failure shows inline message", False)
    label = await page.text_content("#retryLabel")
    check("Retry button restored after failure", label == "Try Again", label)
    disabled = await page.get_attribute("#btnRetry", "disabled")
    check("Retry button re-enabled", disabled is None)

    await page.click("#btnCheck")
    try:
        await page.wait_for_function(
            "document.getElementById('checkLabel').textContent === 'Checking...'", timeout=2000)
        check("Check Connection shows 'Checking...'", True)
    except Exception:
        check("Check Connection shows 'Checking...'", False)
    try:
        await page.wait_for_function(
            "['No internet connection.','NGIS is currently unavailable.']"
            ".includes(document.getElementById('feedback').textContent)", timeout=10000)
        check("Check failure shows accurate inline result", True)
    except Exception:
        check("Check failure shows accurate inline result", False,
              await page.text_content("#feedback"))
    # No fake success
    fake = await page.evaluate("document.getElementById('feedback').textContent.includes('restored')")
    check("No fake 'restored' message on failure", not fake)
    await page.close()

    # Restored flow
    page = await browser.new_page(viewport={"width": 1280, "height": 800})
    await page.goto(f"{OFFLINE_URL}?ngis-sim=online")
    await page.wait_for_timeout(400)
    await page.click("#btnCheck")
    try:
        await page.wait_for_function(
            "document.getElementById('feedback').textContent === 'Connection restored.'",
            timeout=10000)
        check("Restored flow shows green 'Connection restored.'", True)
    except Exception:
        check("Restored flow shows 'Connection restored.'", False,
              await page.text_content("#feedback"))
    try:
        await page.wait_for_function(
            "document.body.classList.contains('is-restoring')", timeout=2000)
        check("Fade-out transition class applied", True)
    except Exception:
        check("Fade-out transition class applied", False)
    await page.close()


async def reduced_motion(browser):
    print("\n[3] Reduced motion")
    page = await browser.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    await page.goto(OFFLINE_URL)
    await page.wait_for_timeout(300)
    anim = await page.evaluate(
        "getComputedStyle(document.querySelector('.offline-art')).animationName")
    check("prefers-reduced-motion: illustration entrance animation disabled",
          anim in ("none", ""), anim)
    await page.close()


async def real_sw_offline(browser):
    print("\n[4] REAL service-worker offline navigation")
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    page = await ctx.new_page()
    # Load any same-origin page, then register the service worker directly
    # (error/standalone pages intentionally do not load layout.js).
    await page.goto(OFFLINE_URL, wait_until="load")
    await page.evaluate("navigator.serviceWorker.register('/service-worker.js')")
    try:
        await page.wait_for_function(
            "navigator.serviceWorker.getRegistration()"
            ".then(r => Boolean(r && r.active && r.active.state === 'activated'))",
            timeout=15000)
        check("Service worker registered & active", True)
    except Exception:
        check("Service worker registered & active", False)

    precached = await page.evaluate(
        "caches.keys().then(ks => Promise.all(ks.map(k => caches.match('/pages/shared/offline.html'))))"
        ".then(rs => rs.some(Boolean))")
    check("offline.html present in SW cache", precached is True, str(precached))

    await ctx.set_offline(True)
    try:
        await page.goto(BASE + "/pages/teacher/teacher.html", wait_until="load", timeout=15000)
        title = await page.evaluate("document.querySelector('.offline-title')?.textContent || ''")
        check("Offline navigation serves approved offline page", title == "Connection unavailable",
              repr(title))
        url_stayed = await page.evaluate("location.pathname")
        check("URL stays on originally requested route",
              url_stayed == "/pages/teacher/teacher.html", url_stayed)
    except Exception as exc:
        check("Offline navigation serves approved offline page", False, str(exc)[:120])

    await ctx.set_offline(False)
    try:
        await page.click("#btnCheck", timeout=3000)
        await page.wait_for_function(
            "document.getElementById('feedback').textContent === 'Connection restored.'",
            timeout=10000)
        check("Real recovery: Check Connection succeeds when back online", True)
        await page.wait_for_function(
            "!document.querySelector('.offline-title')", timeout=10000)
        check("Reload restores originally requested route (left offline page)", True)
    except Exception as exc:
        check("Real recovery flow", False, str(exc)[:120])
    await ctx.close()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        await layout_sweep(browser)
        await interaction_states(browser)
        await reduced_motion(browser)
        await real_sw_offline(browser)
        await browser.close()

    print(f"\n===== RESULT: {passed} passed, {len(failures)} failed =====")
    for f in failures:
        print("  FAIL:", f)
    sys.exit(1 if failures else 0)


asyncio.run(main())
