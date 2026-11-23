from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, vp_name in [(1440, 'desktop_1440'), (1024, 'tablet_1024'), (768, 'tablet_768'), (375, 'mobile_375')]:
        page = b.new_page(viewport={"width": w, "height": 800})
        page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
        page.wait_for_timeout(500)
        
        # Test setting .ngis-navbar-on-hero to background: #176B45
        page.evaluate("""() => {
            const style = document.createElement('style');
            style.textContent = `
                .ngis-navbar.ngis-navbar-on-hero {
                    background: #176B45 !important;
                    background-color: #176B45 !important;
                }
                .main > .hero.hero-main,
                .main > .hero:has(.hero-body),
                .main > #heroBanner:has(.hero-body) {
                    margin-top: 0 !important;
                    padding-top: 20px !important;
                }
            `;
            document.head.appendChild(style);
        }""")
        
        shot = f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/test_seamless_{vp_name}.png"
        page.screenshot(path=shot)
        im = Image.open(shot)
        
        print(f"[{vp_name}]")
        print("  Navbar at (100, 20):", im.getpixel((100, 20)))
        print("  Navbar at (100, 50):", im.getpixel((100, 50)))
        print("  Search at (500, 36):", im.getpixel((500, 36)))
        print("  Hero at (100, 100):", im.getpixel((100, 100)))
        page.close()
    b.close()
