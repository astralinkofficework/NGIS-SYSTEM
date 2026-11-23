import os
from playwright.sync_api import sync_playwright

PAGES = [
    ('student-timetable.html', 'http://127.0.0.1:3000/pages/student/student-timetable.html'),
    ('student-services.html', 'http://127.0.0.1:3000/pages/student/student-services.html'),
    ('student-attendance.html', 'http://127.0.0.1:3000/pages/student/student-attendance.html'),
    ('student-grades.html', 'http://127.0.0.1:3000/pages/student/student-grades.html'),
]

VIEWPORTS = [
    ('desktop_1440', 1440, 900),
    ('tablet_768', 768, 1024),
    ('mobile_375', 375, 812),
    ('mobile_320', 320, 600),
]

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for page_name, url in PAGES:
            print(f"=== Testing {page_name} ===")
            for vp_name, width, height in VIEWPORTS:
                page = browser.new_page(viewport={"width": width, "height": height})
                page.goto(url, wait_until="networkidle")
                page.wait_for_timeout(800)
                
                info = page.evaluate("""() => {
                    const hero = document.getElementById('heroBanner') || document.querySelector('.hero');
                    const heroBody = hero ? hero.querySelector('.hero-body') : null;
                    const heroText = hero ? hero.querySelector('.hero-text') : null;
                    const heroDate = hero ? hero.querySelector('.hero-date') : null;
                    const heroTitle = hero ? hero.querySelector('.hero-title') : null;
                    const heroGreeting = hero ? hero.querySelector('.hero-greeting') : null;
                    const nav = document.querySelector('.ngis-navbar') || document.querySelector('.hero-topbar');
                    const subpage = document.querySelector('.subpage-container') || document.querySelector('.page') || document.querySelector('.dash-overlap');
                    const main = document.querySelector('main.main');
                    
                    const heroRect = hero ? hero.getBoundingClientRect() : null;
                    const heroBodyRect = heroBody ? heroBody.getBoundingClientRect() : null;
                    const heroTextRect = heroText ? heroText.getBoundingClientRect() : null;
                    const subpageRect = subpage ? subpage.getBoundingClientRect() : null;
                    const mainRect = main ? main.getBoundingClientRect() : null;
                    
                    const coversText = (heroTextRect && subpageRect) ? subpageRect.top < heroTextRect.bottom : false;
                    const clearance = (heroTextRect && subpageRect) ? (subpageRect.top - heroTextRect.bottom) : null;
                    
                    return {
                        hasHero: !!hero,
                        hasHeroBody: !!heroBody,
                        heroDate: heroDate ? heroDate.textContent.trim() : null,
                        heroTitle: heroTitle ? heroTitle.textContent.trim() : null,
                        heroGreeting: heroGreeting ? heroGreeting.textContent.trim() : null,
                        heroRect: heroRect ? {
                            x: heroRect.x,
                            y: heroRect.y,
                            width: heroRect.width,
                            height: heroRect.height,
                            right: heroRect.right
                        } : null,
                        mainRect: mainRect ? {
                            x: mainRect.x,
                            y: mainRect.y,
                            width: mainRect.width,
                            height: mainRect.height,
                            paddingLeft: window.getComputedStyle(main).paddingLeft,
                            paddingRight: window.getComputedStyle(main).paddingRight
                        } : null,
                        windowWidth: window.innerWidth,
                        coversText,
                        clearance
                    };
                }""")
                print(f"[{vp_name}] info: {info}")
                
                # Take screenshot
                prefix = page_name.replace('.html', '')
                screenshot_path = os.path.join(ARTIFACT_DIR, f"hero_{prefix}_{vp_name}.png")
                page.screenshot(path=screenshot_path, full_page=False)
                
                page.close()
        browser.close()

if __name__ == '__main__':
    main()
