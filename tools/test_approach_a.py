from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    # Approach A:
    # Set navbar to position: absolute; top: 0; left: 0; width: 100%; z-index: 50;
    page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        nav.style.position = 'absolute';
        nav.style.top = '0px';
        nav.style.left = '0px';
        nav.style.width = '100%';
        nav.style.zIndex = '50';
        
        // And hero banner starts at 0, with padding-top 72px so text is below navbar
        const h = document.getElementById('heroBanner');
        h.style.marginTop = '0px';
        h.style.paddingTop = '72px';
        
        const m = document.querySelector('main.main');
        m.style.marginTop = '0px';
    }""")
    
    page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/approach_a.png")
    imA = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/approach_a.png")
    print("Approach A (position absolute):")
    print("  at (100, 20):", imA.getpixel((100, 20)))
    print("  at (100, 60):", imA.getpixel((100, 60)))
    print("  at (500, 36) [search input]:", imA.getpixel((500, 36)))
    print("  at (100, 90) [hero body]:", imA.getpixel((100, 90)))
    
    # Check if navbar scrolls away when page scrolls:
    page.evaluate("() => window.scrollTo(0, 300)")
    page.wait_for_timeout(200)
    scrollNavY = page.evaluate("() => document.getElementById('ngisGlobalNavbar').getBoundingClientRect().top")
    print("  When scrolled 300px, navbar getBoundingClientRect().top =", scrollNavY)
    
    b.close()
