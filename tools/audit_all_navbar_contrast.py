from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    pages_to_test = [
        'http://127.0.0.1:3000/pages/student/student-attendance.html',
        'http://127.0.0.1:3000/pages/student/student-timetable.html',
        'http://127.0.0.1:3000/pages/student/student-calendar.html',
        'http://127.0.0.1:3000/pages/student/student-services.html',
        'http://127.0.0.1:3000/pages/student/student.html',
        'http://127.0.0.1:3000/pages/shared/announcements.html?portal=student',
        'http://127.0.0.1:3000/pages/admin/admin.html',
        'http://127.0.0.1:3000/pages/teacher/teacher.html'
    ]
    
    for url in pages_to_test:
        page.goto(url, wait_until='networkidle')
        page.wait_for_timeout(800)
        res = page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const hero = document.querySelector('.hero, #heroBanner');
            const brandTitle = document.querySelector('.ngis-nav-brand-title');
            const searchInput = document.querySelector('.ngis-nav-search-input');
            const profileName = document.querySelector('.ngis-profile-name');
            const navBtn = document.querySelector('.ngis-nav-btn');
            
            return {
                nb_bg: nb ? getComputedStyle(nb).backgroundColor : null,
                nb_has_class: nb ? nb.classList.contains('ngis-navbar-on-hero') : false,
                hero_bg: hero ? getComputedStyle(hero).backgroundColor : null,
                hero_display: hero ? getComputedStyle(hero).display : null,
                brandTitle_color: brandTitle ? getComputedStyle(brandTitle).color : null,
                searchInput_color: searchInput ? getComputedStyle(searchInput).color : null,
                searchInput_bg: searchInput ? getComputedStyle(searchInput).backgroundColor : null,
                profileName_color: profileName ? getComputedStyle(profileName).color : null,
                navBtn_color: navBtn ? getComputedStyle(navBtn).color : null
            };
        }""")
        print(f"=== {url.split('/')[-1]} ===")
        print(res)
        
    browser.close()
