import os
from playwright.sync_api import sync_playwright

VIEWPORTS = [
    (320, 568, 'mobile_320'),
    (375, 667, 'mobile_375'),
    (390, 844, 'mobile_390'),
    (430, 932, 'mobile_430'),
    (768, 1024, 'tablet_768'),
    (1024, 768, 'tablet_1024'),
    (1440, 900, 'desktop_1440')
]

def check():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for w, h, name in VIEWPORTS:
            page = browser.new_page(viewport={'width': w, 'height': h})
            page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
            page.wait_for_timeout(800)
            
            # Check horizontal overflow
            data = page.evaluate('''() => {
                const doc = document.documentElement;
                const scrollW = doc.scrollWidth;
                const clientW = doc.clientWidth;
                
                // Find all elements wider than clientW
                const overflowers = [];
                document.querySelectorAll('*').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.right > clientW + 1 || rect.width > clientW + 1) {
                        overflowers.push({
                            tag: el.tagName,
                            id: el.id,
                            className: el.className,
                            right: rect.right,
                            width: rect.width
                        });
                    }
                });
                
                // Check hamburger button on mobile
                const hamburger = document.querySelector('[data-action="toggle-sidebar"], .hamburger-btn, .mobile-hamburger-btn, .htb-hamburger');
                const hero = document.querySelector('header.hero, #heroBanner, .hero');
                const heroBg = hero ? window.getComputedStyle(hero).backgroundColor : null;
                const heroVisible = hero ? hero.offsetHeight > 0 : false;
                
                return {
                    scrollWidth: scrollW,
                    clientWidth: clientW,
                    hasOverflow: scrollW > clientW,
                    overflowersCount: overflowers.length,
                    topOverflowers: overflowers.slice(0, 5),
                    hasHamburger: !!hamburger,
                    hamburgerVisible: hamburger ? window.getComputedStyle(hamburger).display !== 'none' : false,
                    heroBg,
                    heroVisible
                };
            }''')
            print(f"Viewport {name} ({w}x{h}):")
            print(f"  Overflow: {data['hasOverflow']} (scroll={data['scrollWidth']}, client={data['clientWidth']})")
            if data['overflowersCount'] > 0:
                print(f"  Overflowing elements ({data['overflowersCount']}):")
                for o in data['topOverflowers']:
                    print(f"    <{o['tag']} id='{o['id']}' class='{o['className'][:50]}'> width={o['width']}, right={o['right']}")
            print(f"  Hamburger: {data['hasHamburger']}, visible: {data['hamburgerVisible']}")
            print(f"  Hero BG: {data['heroBg']}, Hero visible: {data['heroVisible']}")
            
            page.screenshot(path=f'tools/ann_{name}.png')
            page.close()
            
        browser.close()

if __name__ == '__main__':
    check()
