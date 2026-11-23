from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    # Hide navbar
    page.evaluate("() => document.getElementById('ngisGlobalNavbar').style.display = 'none'")
    page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/hide_nav.png")
    
    im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/hide_nav.png")
    for y in range(0, 100, 10):
        print(f"Without nav, y={y}: {im.getpixel((100, y))}")
    b.close()
