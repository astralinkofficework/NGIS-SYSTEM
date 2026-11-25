import os
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 800})
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))

    # 1. Test Khmer Hub
    page.goto('http://localhost:3000/pages/shared/department.html?id=khmer&portal=student')
    page.wait_for_timeout(1000)

    title = page.evaluate('() => document.querySelector(".hero-title") ? document.querySelector(".hero-title").innerText : null')
    greeting_info = page.evaluate('''() => {
        const el = document.querySelector(".hero-greeting");
        if (!el) return { exists: false };
        const style = window.getComputedStyle(el);
        return {
            exists: true,
            display: style.display,
            visibility: style.visibility,
            text: el.innerText.trim(),
            offsetHeight: el.offsetHeight
        };
    }''')
    print(f"Khmer Title: {title}")
    print(f"Khmer Greeting Info: {greeting_info}")
    page.screenshot(path=os.path.join(output_dir, "dept_khmer_no_desc.png"))

    # 2. Test English Hub
    page.goto('http://localhost:3000/pages/shared/department.html?id=english&portal=student')
    page.wait_for_timeout(1000)
    eng_title = page.evaluate('() => document.querySelector(".hero-title") ? document.querySelector(".hero-title").innerText : null')
    eng_greeting = page.evaluate('''() => {
        const el = document.querySelector(".hero-greeting");
        if (!el) return { exists: false };
        const style = window.getComputedStyle(el);
        return {
            exists: true,
            display: style.display,
            text: el.innerText.trim(),
            offsetHeight: el.offsetHeight
        };
    }''')
    print(f"English Title: {eng_title}")
    print(f"English Greeting Info: {eng_greeting}")
    page.screenshot(path=os.path.join(output_dir, "dept_english_no_desc.png"))

    print(f"Errors: {errors}")
    browser.close()

print("Hero description check complete!")
