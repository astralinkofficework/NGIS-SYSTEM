from playwright.sync_api import sync_playwright

VIEWPORTS = [
    (320, 568, 'mobile_320'),
    (375, 812, 'mobile_375'),
    (768, 1024, 'tablet_768'),
    (1024, 768, 'tablet_1024'),
    (1440, 900, 'desktop_1440')
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for w, h, name in VIEWPORTS:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
        page.wait_for_timeout(800)
        
        info = page.evaluate('''() => {
            const issues = [];
            const clientW = document.documentElement.clientWidth;
            
            // Check body/main width
            if (document.body.scrollWidth > clientW) {
                issues.push('Body horizontal scroll: ' + document.body.scrollWidth + ' > ' + clientW);
            }
            
            // Check controls bar
            const controls = document.querySelector('.ann-controls-bar');
            if (controls) {
                const search = controls.querySelector('.ngis-search');
                const rightGroup = controls.querySelector('.flex.items-center.gap-3');
                issues.push('Controls layout: barW=' + controls.offsetWidth + ', searchW=' + (search ? search.offsetWidth : 0) + ', rightW=' + (rightGroup ? rightGroup.offsetWidth : 0));
            }
            
            // Check news lead / hero wrap
            const lead = document.getElementById('annHeroWrap');
            if (lead) {
                issues.push('Lead wrap: w=' + lead.offsetWidth + ', h=' + lead.offsetHeight);
            }
            
            // Check content grid
            const contentGrid = document.querySelector('.ann-content-grid');
            if (contentGrid) {
                const cols = window.getComputedStyle(contentGrid).gridTemplateColumns;
                issues.push('Content grid cols: ' + cols);
            }
            
            // Check mag grid
            const magGrid = document.getElementById('annMagGrid');
            if (magGrid) {
                const cols = window.getComputedStyle(magGrid).gridTemplateColumns;
                issues.push('Mag grid cols: ' + cols);
            }
            
            return issues;
        }''')
        print(f'=== Viewport {name} ({w}x{h}) ===')
        for iss in info:
            print(' ', iss)
        page.close()
    browser.close()
