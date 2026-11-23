import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

async def test_viewport(browser, width, height, name):
    print(f"\n==================== TESTING VIEWPORT: {name} ({width}x{height}) ====================")
    page = await browser.new_page(viewport={"width": width, "height": height})
    await page.goto("http://127.0.0.1:3000/pages/student/student-services.html")
    await page.wait_for_load_state("domcontentloaded")
    await page.wait_for_timeout(1000)

    # Open modal
    print("Opening modal...")
    hero_btn = page.locator("#openNewRequestHeroBtn")
    if await hero_btn.is_visible():
        await hero_btn.click()
    else:
        # On mobile, might be another button or fab
        fab = page.locator("#fabNewRequestBtn")
        if await fab.is_visible():
            await fab.click()
        else:
            await page.locator("button:has-text('New Service Request')").first.click()

    await page.wait_for_timeout(500)

    # STEP 1
    print("\n--- STEP 1: Select Service ---")
    next_vis = await page.locator("#srvNextBtn").is_visible()
    next_disp = await page.evaluate("() => window.getComputedStyle(document.getElementById('srvNextBtn')).display")
    submit_vis = await page.locator("#srvSubmitBtn").is_visible()
    submit_disp = await page.evaluate("() => window.getComputedStyle(document.getElementById('srvSubmitBtn')).display")
    prev_dis = await page.locator("#srvPrevBtn").is_disabled()
    cancel_vis = await page.locator("#srvCancelBtn").is_visible()

    print(f"Step 1: Next visible={next_vis} (display={next_disp}), Submit visible={submit_vis} (display={submit_disp})")
    print(f"Step 1: Prev disabled={prev_dis}, Cancel visible={cancel_vis}")
    assert next_vis == True, "Step 1: Continue button must be visible"
    assert submit_vis == False, "Step 1: Submit button must be hidden"
    assert prev_dis == True, "Step 1: Back button must be disabled"
    assert cancel_vis == True, "Step 1: Cancel button must be visible"
    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_step1.png"))

    # STEP 2
    print("\n--- STEP 2: Request Information ---")
    await page.locator("#srvNextBtn").click()
    await page.wait_for_timeout(300)
    next_vis = await page.locator("#srvNextBtn").is_visible()
    submit_vis = await page.locator("#srvSubmitBtn").is_visible()
    prev_dis = await page.locator("#srvPrevBtn").is_disabled()
    print(f"Step 2: Next visible={next_vis}, Submit visible={submit_vis}, Prev disabled={prev_dis}")
    assert next_vis == True, "Step 2: Continue button must be visible"
    assert submit_vis == False, "Step 2: Submit button must be hidden"
    assert prev_dis == False, "Step 2: Back button must be enabled"
    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_step2.png"))

    # STEP 3
    print("\n--- STEP 3: Supporting Documents ---")
    await page.locator("#srvNextBtn").click()
    await page.wait_for_timeout(300)
    next_vis = await page.locator("#srvNextBtn").is_visible()
    submit_vis = await page.locator("#srvSubmitBtn").is_visible()
    prev_dis = await page.locator("#srvPrevBtn").is_disabled()
    print(f"Step 3: Next visible={next_vis}, Submit visible={submit_vis}, Prev disabled={prev_dis}")
    assert next_vis == True, "Step 3: Continue button must be visible"
    assert submit_vis == False, "Step 3: Submit button must be hidden"
    assert prev_dis == False, "Step 3: Back button must be enabled"
    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_step3.png"))

    # STEP 4: Review & Submit (CRITICAL REQUIREMENT)
    print("\n--- STEP 4: Review & Submit ---")
    await page.locator("#srvNextBtn").click()
    await page.wait_for_timeout(300)

    next_vis = await page.locator("#srvNextBtn").is_visible()
    next_disp = await page.evaluate("() => window.getComputedStyle(document.getElementById('srvNextBtn')).display")
    submit_vis = await page.locator("#srvSubmitBtn").is_visible()
    submit_disp = await page.evaluate("() => window.getComputedStyle(document.getElementById('srvSubmitBtn')).display")
    submit_dis = await page.locator("#srvSubmitBtn").is_disabled()
    prev_dis = await page.locator("#srvPrevBtn").is_disabled()
    cancel_vis = await page.locator("#srvCancelBtn").is_visible()

    print(f"Step 4: Continue visible={next_vis} (display={next_disp}) [MUST BE FALSE / none]")
    print(f"Step 4: Submit visible={submit_vis} (display={submit_disp}), disabled={submit_dis} [MUST BE DISABLED INITIALLY]")
    print(f"Step 4: Back disabled={prev_dis}, Cancel visible={cancel_vis}")

    assert next_vis == False, "Step 4: Continue button must be COMPLETELY REMOVED / HIDDEN"
    assert next_disp == "none", f"Step 4: Continue button display must be 'none', got '{next_disp}'"
    assert submit_vis == True, "Step 4: Submit button must be visible"
    assert submit_dis == True, "Step 4: Submit button must be disabled before confirmation checkbox is checked"
    assert prev_dis == False, "Step 4: Back button must be enabled"
    assert cancel_vis == True, "Step 4: Cancel button must be visible"
    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_step4_disabled.png"))

    # Check the confirmation checkbox
    print("\nChecking confirmation checkbox...")
    await page.locator("#srvConfirmCheck").check()
    await page.wait_for_timeout(200)

    submit_dis_after = await page.locator("#srvSubmitBtn").is_disabled()
    print(f"Step 4 after checking: Submit disabled={submit_dis_after} [MUST BE FALSE]")
    assert submit_dis_after == False, "Step 4: Submit button must be enabled after checking confirmation checkbox"
    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_step4_enabled.png"))

    # Uncheck to test toggle back to disabled
    print("Unchecking confirmation checkbox to test toggle back...")
    await page.locator("#srvConfirmCheck").uncheck()
    await page.wait_for_timeout(200)
    assert await page.locator("#srvSubmitBtn").is_disabled() == True, "Submit button must disable when unchecked"

    # Re-check to submit
    print("Re-checking confirmation checkbox and submitting...")
    await page.locator("#srvConfirmCheck").check()
    await page.wait_for_timeout(200)
    assert await page.locator("#srvSubmitBtn").is_disabled() == False

    # Click Submit Request and verify loading state
    print("Clicking 'Submit Request'...")
    await page.locator("#srvSubmitBtn").click()

    # Verify loading state immediately
    submit_text = await page.locator("#srvSubmitBtn").inner_text()
    submit_dis_submitting = await page.locator("#srvSubmitBtn").is_disabled()
    print(f"Submitting state: text='{submit_text.strip()}', disabled={submit_dis_submitting}")
    assert submit_dis_submitting == True, "Submit button must be disabled while submitting"
    assert "Submitting" in submit_text, "Submit button must show loading text while submitting"

    # Capture loading state screenshot
    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_step4_submitting.png"))

    # Wait for async submission to finish and modal to close
    print("Waiting for submission to complete...")
    await page.wait_for_timeout(1500)

    modal_vis = await page.locator("#mobileNewRequestModal").is_visible()
    print(f"After submission: Modal visible={modal_vis} [MUST BE FALSE]")
    assert modal_vis == False, "Modal must be closed after successful submission"

    # Verify new request card in list
    first_req = page.locator("#requestsList .request-item").first
    first_req_text = await first_req.inner_text()
    print(f"Top request item in list: {first_req_text.splitlines()[0:3]}")
    assert "SR-" in first_req_text, "New request SR-XXXX must appear at top of requests list"

    await page.screenshot(path=os.path.join(ARTIFACT_DIR, f"wizard_{name}_success.png"))
    print(f"=== PASSED ALL TESTS FOR {name} ===")
    await page.close()

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Desktop
        await test_viewport(browser, 1440, 900, "desktop_1440")
        # Mobile
        await test_viewport(browser, 375, 812, "mobile_375")
        await browser.close()

asyncio.run(main())
