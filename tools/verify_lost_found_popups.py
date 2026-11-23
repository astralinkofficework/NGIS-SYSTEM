import os
import json
from playwright.sync_api import sync_playwright

def verify():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        
        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))
        
        page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        
        # ── Test 1: Report Modal & Clean Submit (No Discard Popup Bug!) ──
        print("=== Test 1: Report Modal & Clean Submit ===")
        page.click("#openReportHeroBtn")
        page.wait_for_timeout(400)
        page.screenshot(path="test_artifacts/lost_found_report_modal_fixed.png")
        
        page.fill("#formTitle", "Scientific Graphing Calculator TI-84")
        page.fill("#formLocation", "Math Lab 105")
        page.fill("#formDate", "2026-11-23")
        page.fill("#formDescription", "Black TI-84 Plus CE with silver keypad in blue silicone cover.")
        page.fill("#formPrivateDetails", "Initials 'SC' etched near charging port.")
        
        page.click("#btnSubmitReport")
        page.wait_for_timeout(800)
        page.screenshot(path="test_artifacts/lost_found_after_report_submit.png")
        
        # Check if discard dialog appeared
        discard_dialog = page.query_selector("#ngisUniversalDialogBackdrop.is-visible")
        print("Discard dialog appeared incorrectly:", bool(discard_dialog))
        assert not discard_dialog, "ERROR: Discard dialog should NOT appear on submit!"
        
        report_modal = page.query_selector("#reportModal")
        print("Report modal visible after submit:", report_modal.is_visible())
        assert not report_modal.is_visible(), "ERROR: Report modal should close on submit!"
        
        # ── Test 2: Detail Modal on User's OWN Report (Mark as Recovered) ──
        print("\n=== Test 2: Detail Modal on User's OWN Report ===")
        my_card = page.locator("article:has-text('Scientific Graphing Calculator TI-84')").first
        my_card.click()
        page.wait_for_timeout(400)
        page.screenshot(path="test_artifacts/lost_found_detail_modal_my_item.png")
        
        btn_recover = page.locator("#detailActionRow button:has-text('Mark as Recovered')")
        print("Mark as Recovered button visible for owner:", btn_recover.is_visible())
        assert btn_recover.is_visible(), "ERROR: 'Mark as Recovered' must be visible for owner!"
        
        close_btn = page.locator("#detailModal button[aria-label='Close'], #detailActionRow button:has-text('Close')").first
        close_btn.click()
        page.wait_for_timeout(400)
        
        # ── Test 3: Detail Modal on Another Student's LOST item & Found Flow ──
        print("\n=== Test 3: Another Student's LOST Item & Found Flow ===")
        other_lost = page.locator("article:has-text('Chemistry Coursebook'), article:has-text('Training Backpack'), article:has-text('Uniform Blazer')").first
        other_lost.click()
        page.wait_for_timeout(400)
        page.screenshot(path="test_artifacts/lost_found_detail_modal_other_lost.png")
        
        btn_found = page.locator("#detailActionRow button:has-text('I Found This Item')")
        print("'I Found This Item' button visible:", btn_found.is_visible())
        assert btn_found.is_visible(), "ERROR: 'I Found This Item' button must be visible for other student's lost item!"
        btn_found.click()
        page.wait_for_timeout(400)
        page.screenshot(path="test_artifacts/lost_found_modal_i_found_this.png")
        
        found_modal = page.query_selector("#foundModal")
        print("Found modal visible:", found_modal.is_visible())
        assert found_modal.is_visible(), "ERROR: foundModal must open!"
        
        page.fill("#foundWhere", "Sensok Gym Bleachers Section B")
        page.select_option("#foundCustody", "Front Reception Desk")
        page.fill("#foundNote", "Handed to Mr. Robert at Main Reception Desk.")
        page.click("#btnSubmitFound")
        page.wait_for_timeout(800)
        page.screenshot(path="test_artifacts/lost_found_after_found_submit.png")
        
        print("Found modal visible after submit:", found_modal.is_visible())
        assert not found_modal.is_visible(), "ERROR: foundModal should close after submit!"
        
        # ── Test 4: Claim Modal on FOUND item ──
        print("\n=== Test 4: Claim Modal on FOUND item ===")
        found_card = page.locator("article:has(span:text-is('FOUND'))").first
        btn_claim_card = found_card.locator("button:has-text('Claim Item')")
        print("btn_claim_card is visible:", btn_claim_card.is_visible())
        btn_claim_card.click()
        page.wait_for_timeout(400)
        page.screenshot(path="test_artifacts/lost_found_claim_modal_fixed.png")
        
        claim_modal = page.query_selector("#claimModal")
        print("Claim modal visible:", claim_modal.is_visible())
        assert claim_modal.is_visible(), "ERROR: claimModal must open!"
        
        page.fill("#claimProof", "Serial number engraved on back plate: SN-492019-B.")
        page.click("#btnSubmitClaim")
        page.wait_for_timeout(800)
        page.screenshot(path="test_artifacts/lost_found_after_claim_submit.png")
        
        print("Claim modal visible after submit:", claim_modal.is_visible())
        assert not claim_modal.is_visible(), "ERROR: claimModal must close after submit!"
        
        # ── Test 5: Escape Key Closes Modal ──
        print("\n=== Test 5: Escape Key Closes Modal ===")
        page.click("#openReportHeroBtn")
        page.wait_for_timeout(300)
        assert page.query_selector("#reportModal").is_visible()
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        print("Report modal closed via Escape:", not page.query_selector("#reportModal").is_visible())
        assert not page.query_selector("#reportModal").is_visible(), "ERROR: Escape key must close modal!"
        
        print("\n=== Console Errors ===")
        print("Errors:", console_errors)
        assert len(console_errors) == 0, f"ERROR: Console errors detected: {console_errors}"
        
        print("\nALL POPUP TESTS PASSED SUCCESSFULLY!")
        browser.close()

if __name__ == "__main__":
    verify()
