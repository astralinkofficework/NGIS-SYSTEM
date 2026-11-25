from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')

    # Toggle dark mode
    page.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
    page.wait_for_timeout(300)

    dark_shot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\profile_clean_transparent_dark.png'
    page.screenshot(path=dark_shot, full_page=False)
    print(f"Saved dark mode screenshot: {dark_shot}")
    browser.close()
