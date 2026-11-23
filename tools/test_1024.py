from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    shot_path = "C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/debug_1024.png"
    page.screenshot(path=shot_path)
    
    data = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const hero = document.getElementById('heroBanner');
        const main = document.querySelector('main.main');
        return {
            navRect: nav ? nav.getBoundingClientRect() : null,
            heroRect: hero ? hero.getBoundingClientRect() : null,
            mainRect: main ? main.getBoundingClientRect() : null,
            heroMarginTop: hero ? window.getComputedStyle(hero).marginTop : null,
            heroPaddingTop: hero ? window.getComputedStyle(hero).paddingTop : null,
            mainMarginTop: main ? window.getComputedStyle(main).marginTop : null,
            mainPaddingTop: main ? window.getComputedStyle(main).paddingTop : null,
            navClasses: nav ? nav.className : null
        };
    }""")
    print("1024px data:", data)
    
    im = Image.open(shot_path)
    print("Pixel at (100, 20):", im.getpixel((100, 20)))
    print("Pixel at (100, 60):", im.getpixel((100, 60)))
    print("Pixel at (100, 90):", im.getpixel((100, 90)))
    
    b.close()
