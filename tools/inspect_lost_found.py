import os
import json
from playwright.sync_api import sync_playwright

def inspect():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        
        console_logs = []
        page.on("console", lambda msg: console_logs.append(f"[{msg.type}] {msg.text}"))
        page.on("pageerror", lambda err: console_logs.append(f"[ERROR] {err}"))
        
        page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        
        # Test Report Modal
        print("\n--- 1. Testing Report Modal ---")
        page.click("#openReportHeroBtn")
        page.wait_for_timeout(300)
        page.fill("#formTitle", "MacBook Air M2 Silver")
        page.fill("#formLocation", "Library 2nd Floor Study Room")
        page.fill("#formDate", "2026-11-23")
        page.fill("#formDescription", "Silver MacBook Air with an NGIS sticker on the bottom casing.")
        page.fill("#formPrivateDetails", "Username is seila.chan, battery cycle 142")
        
        # Submit report
        page.click("#btnSubmitReport")
        page.wait_for_timeout(1000)
        page.screenshot(path="test_artifacts/after_report_submit.png")
        
        # Check if toast appeared
        toasts = page.query_selector_all(".ngis-toast, .toast, [class*='toast']")
        print("Toasts found after report submit:", len(toasts))
        for t in toasts:
            print("  Toast text:", t.inner_text())

        # Test Detail Modal on a FOUND item
        print("\n--- 2. Testing Detail Modal on FOUND item ---")
        # Find an article with FOUND badge
        found_card = page.locator("article:has-text('FOUND')").first
        if found_card:
            found_card.click()
            page.wait_for_timeout(500)
            page.screenshot(path="test_artifacts/detail_modal_found.png")
            
            # Check claim button in detail modal
            claim_btn = page.locator("#detailActionRow button:has-text('I Believe This Is Mine')")
            print("Claim button visible in detail modal:", claim_btn.is_visible())
            if claim_btn.is_visible():
                claim_btn.click()
                page.wait_for_timeout(500)
                page.screenshot(path="test_artifacts/claim_modal_open.png")
                
                # Fill claim form
                page.fill("#claimProof", "The lock screen shows a photo of my golden retriever and student ID #STU-2024-089.")
                page.click("#btnSubmitClaim")
                page.wait_for_timeout(1000)
                page.screenshot(path="test_artifacts/after_claim_submit.png")
                
                toasts = page.query_selector_all(".ngis-toast, .toast, [class*='toast']")
                print("Toasts found after claim submit:", len(toasts))
                for t in toasts:
                    print("  Toast text:", t.inner_text())

        # Check console logs
        print("\n--- Console Logs during operations ---")
        for log in console_logs:
            print("  ", log)

        browser.close()

if __name__ == "__main__":
    inspect()
