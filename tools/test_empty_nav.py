from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    # Check what happens if we remove the children of ngisGlobalNavbar
    # Keep the header itself empty
    page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        while (nav.firstChild) nav.removeChild(nav.firstChild);
    }""")
    page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_empty_nav.png")
    im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_empty_nav.png")
    print("Empty header: pixel at (100, 60) =", im.getpixel((100, 60)))
    print("Empty header: pixel at (100, 10) =", im.getpixel((100, 10)))
    
    b.close()
