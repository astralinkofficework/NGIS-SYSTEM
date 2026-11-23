from playwright.sync_api import sync_playwright

urls = [
    ('Student Services', 'http://127.0.0.1:3000/pages/student/student-services.html'),
    ('Student Dashboard', 'http://127.0.0.1:3000/pages/student/student.html'),
    ('Teacher Dashboard', 'http://127.0.0.1:3000/pages/teacher/teacher.html'),
    ('Principal Dashboard', 'http://127.0.0.1:3000/pages/principal/principal.html'),
    ('Admin Dashboard', 'http://127.0.0.1:3000/pages/admin/admin.html'),
    ('Department Hub', 'http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student')
]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={'width': 1280, 'height': 800})
    
    for name, url in urls:
        page.goto(url, wait_until='networkidle')
        data = page.evaluate("""() => {
            const nav = document.getElementById('ngisGlobalNavbar');
            const hero = document.getElementById('heroBanner') || document.querySelector('.hero');
            const body = document.body;
            const main = document.querySelector('.main');
            
            const navStyle = nav ? window.getComputedStyle(nav) : null;
            const heroStyle = hero ? window.getComputedStyle(hero) : null;
            const bodyStyle = window.getComputedStyle(body);
            
            return {
                bodyBg: bodyStyle.backgroundColor,
                navBg: navStyle ? navStyle.backgroundColor : 'none',
                navBorderBottom: navStyle ? navStyle.borderBottom : 'none',
                navTop: nav ? nav.getBoundingClientRect().top : null,
                navHeight: nav ? nav.getBoundingClientRect().height : null,
                heroBg: heroStyle ? heroStyle.backgroundColor : 'none',
                heroTop: hero ? hero.getBoundingClientRect().top : null,
                heroHeight: hero ? hero.getBoundingClientRect().height : null,
                heroDisplay: heroStyle ? heroStyle.display : 'none',
                hasHeroStrip: hero ? Boolean(hero.querySelector('.hero-strip')) : false,
                hasHeroBody: hero ? Boolean(hero.querySelector('.hero-body')) : false,
            };
        }""")
        print(f"[{name}] {url}")
        print(f"  Body bg: {data['bodyBg']}")
        print(f"  Nav bg: {data['navBg']}, border-bottom: {data['navBorderBottom']}, bbox: top={data['navTop']}, height={data['navHeight']}")
        print(f"  Hero bg: {data['heroBg']}, display: {data['heroDisplay']}, bbox: top={data['heroTop']}, height={data['heroHeight']}, strip={data['hasHeroStrip']}, body={data['hasHeroBody']}")
        print()
    b.close()
