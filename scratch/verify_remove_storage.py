from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    
    page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html")
    page.wait_for_timeout(1000)
    
    box = page.query_selector(".nb-storage-box")
    print(f"Storage box present: {box is not None}")
    print(f"Page errors: {errors}")
    
    page.screenshot(path="scratch/notebook_without_storage.png")
    browser.close()
    
    if box is None and len(errors) == 0:
        print("VERIFICATION SUCCESSFUL: Storage box completely removed, zero JS errors.")
    else:
        print("VERIFICATION FAILED")
