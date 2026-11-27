from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html")
    page.wait_for_timeout(1000)
    page.screenshot(path="scratch/nb_home.png")
    
    # Click to open editor or click New Document
    new_btn = page.query_selector("button:has-text('New')")
    if new_btn:
        new_btn.click()
        page.wait_for_timeout(500)
        doc_btn = page.query_selector("[data-create='document']")
        if doc_btn:
            doc_btn.click()
            page.wait_for_timeout(1000)
    
    page.screenshot(path="scratch/nb_editor.png")
    browser.close()
print("Screenshots taken.")
