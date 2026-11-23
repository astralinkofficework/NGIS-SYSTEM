from playwright.sync_api import sync_playwright
import json

VIEWPORTS = [
    ("desktop_1440", 1440, 900),
    ("tablet_768", 768, 1024),
    ("mobile_375", 375, 667)
]

def inspect_hero_timetable():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for vp_name, w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="networkidle")
            page.wait_for_timeout(300)
            
            info = page.evaluate('''() => {
                const nav = document.getElementById('ngisGlobalNavbar');
                const hero = document.querySelector('.hero, #heroBanner');
                const heroRect = hero ? hero.getBoundingClientRect() : null;
                const heroBody = hero ? hero.querySelector('.hero-body') : null;
                const heroText = hero ? hero.querySelector('.hero-text') : null;
                const subpage = document.querySelector('.subpage-container, .main > div:not(.hero)');
                const subpageRect = subpage ? subpage.getBoundingClientRect() : null;
                
                return {
                    windowWidth: window.innerWidth,
                    navRect: nav ? nav.getBoundingClientRect() : null,
                    heroRect: hero ? hero.getBoundingClientRect() : null,
                    heroBg: hero ? window.getComputedStyle(hero).backgroundColor : null,
                    heroWidth: hero ? window.getComputedStyle(hero).width : null,
                    heroBodyRect: heroBody ? heroBody.getBoundingClientRect() : null,
                    heroTextRect: heroText ? heroText.getBoundingClientRect() : null,
                    subpageRect: subpage ? subpage.getBoundingClientRect() : null,
                    subpageMarginTop: subpage ? window.getComputedStyle(subpage).marginTop : null,
                    subpagePaddingTop: subpage ? window.getComputedStyle(subpage).paddingTop : null,
                    overlapDistance: (heroRect && subpageRect) ? (heroRect.bottom - subpageRect.top) : null,
                    coversText: (heroText && subpageRect) ? (subpageRect.top < heroText.getBoundingClientRect().bottom) : null
                };
            }''')
            print(f"=== {vp_name} ===")
            print(json.dumps(info, indent=2))
            page.screenshot(path=f"test_artifacts/hero_timetable_{vp_name}.png")
            page.close()
        browser.close()

if __name__ == "__main__":
    inspect_hero_timetable()
