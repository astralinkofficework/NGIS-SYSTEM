from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    # Try different style adjustments and see which one makes pixel (100, 60) GREEN (23, 107, 69)
    # Test 1: heroBanner z-index
    page.evaluate("""() => {
        const h = document.getElementById('heroBanner');
        h.style.zIndex = '40';
        h.style.position = 'relative';
    }""")
    page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_zindex.png")
    im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_zindex.png")
    print("Test 1 (z-index 40): pixel at (100, 60) =", im.getpixel((100, 60)))
    print("Test 1: pixel at (100, 10) =", im.getpixel((100, 10)))
    
    # Test 2: main margin-top
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(800)
    page.evaluate("""() => {
        const m = document.querySelector('main.main');
        m.style.marginTop = '-72px';
        const h = document.getElementById('heroBanner');
        h.style.marginTop = '0px';
    }""")
    page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_main_pullup.png")
    im2 = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_main_pullup.png")
    print("Test 2 (main pullup): pixel at (100, 60) =", im2.getpixel((100, 60)))
    print("Test 2: pixel at (100, 10) =", im2.getpixel((100, 10)))
    
    b.close()
