from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    # Let's apply:
    # 1) main:has(#heroBanner) { margin-top: -72px !important; }
    # 2) heroBanner { margin-top: 0 !important; }
    page.evaluate("""() => {
        const style = document.createElement('style');
        style.textContent = `
            .main:has(#heroBanner), .main:has(.hero) {
                margin-top: -72px !important;
            }
            .hero.hero-main, #heroBanner {
                margin-top: 0 !important;
                padding-top: 72px !important;
            }
        `;
        document.head.appendChild(style);
    }""")
    
    shot_path = "C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_main_fix.png"
    page.screenshot(path=shot_path)
    im = Image.open(shot_path)
    
    print("WITH MAIN MARGIN-TOP -72px:")
    for y in range(0, 80, 10):
        print(f"y={y}: {im.getpixel((100, y))}")
    for y in range(0, 80, 10):
        print(f"Search area at (500, {y}): {im.getpixel((500, y))}")
    b.close()
