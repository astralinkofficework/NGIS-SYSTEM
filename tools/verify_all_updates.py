from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    # 1. Test departments.html
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student')
    page.wait_for_timeout(1000)
    
    depts_check = page.evaluate("""() => {
        return {
            hasHero: Boolean(document.querySelector('.hero')),
            heroTitle: document.querySelector('.hero-title')?.textContent?.trim(),
            hasCategoryFilters: Boolean(document.getElementById('dept-category-filters')),
            hasCountBadge: Boolean(document.getElementById('dept-count-badge')),
            hasSearch: Boolean(document.getElementById('dept-search')),
            searchPlaceholder: document.getElementById('dept-search')?.placeholder,
            subjectBadgesCount: document.querySelectorAll('.dept-card span[class*="rounded-full"]:not([class*="w-1.5"])').length,
            navBg: window.getComputedStyle(document.getElementById('ngisGlobalNavbar')).backgroundColor,
            navTitleColor: window.getComputedStyle(document.querySelector('.ngis-nav-brand-title')).color
        };
    }""")
    print('departments.html:', depts_check)
    page.screenshot(path='tools/verify_departments_desktop.png')

    # Test departments search filter
    page.fill('#dept-search', 'math')
    page.wait_for_timeout(300)
    visible_cards = page.evaluate("""() => {
        return Array.from(document.querySelectorAll('.dept-card')).filter(c => window.getComputedStyle(c).display !== 'none').length;
    }""")
    print('departments.html search "math" visible cards:', visible_cards)
    page.screenshot(path='tools/verify_departments_search_math.png')

    # 2. Test department.html?id=english
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student')
    page.wait_for_timeout(1000)
    hub_check = page.evaluate("""() => {
        return {
            hasHero: Boolean(document.querySelector('.hero')),
            heroTitle: document.querySelector('.hero-title')?.textContent?.trim(),
            hasOldActionRow: Boolean(document.querySelector('.hub-back-btn')),
            hasOldCourseName: Boolean(document.getElementById('studentCourseName')),
            hasOldQuickSwitcher: Boolean(document.getElementById('dept-quick-switcher')),
            hasHubSearch: Boolean(document.getElementById('hub-search')),
            hubSearchPlaceholder: document.getElementById('hub-search')?.placeholder,
            hubCardsCount: document.querySelectorAll('.hub-card').length,
            navBg: window.getComputedStyle(document.getElementById('ngisGlobalNavbar')).backgroundColor,
            navTitleColor: window.getComputedStyle(document.querySelector('.ngis-nav-brand-title')).color
        };
    }""")
    print('department.html:', hub_check)
    page.screenshot(path='tools/verify_department_hub_desktop.png')

    # Test hub search filter
    page.fill('#hub-search', 'exam')
    page.wait_for_timeout(300)
    visible_hub = page.evaluate("""() => {
        return Array.from(document.querySelectorAll('.hub-card')).filter(c => window.getComputedStyle(c).display !== 'none').length;
    }""")
    print('department.html search "exam" visible cards:', visible_hub)
    page.screenshot(path='tools/verify_department_hub_search_exam.png')

    # 3. Test student-assignments.html
    page.goto('http://127.0.0.1:3000/pages/student/student-assignments.html')
    page.wait_for_timeout(1000)
    ass_check = page.evaluate("""() => {
        return {
            hasHeroBody: Boolean(document.querySelector('.hero-body')),
            hasHeroMain: Boolean(document.querySelector('.hero.hero-main')),
            containerTop: document.querySelector('.subpage-container')?.getBoundingClientRect().top
        };
    }""")
    print('student-assignments.html:', ass_check)
    page.screenshot(path='tools/verify_assignments_desktop.png')

    # 4. Test student-timetable.html
    page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html')
    page.wait_for_timeout(1000)
    tt_check = page.evaluate("""() => {
        return {
            hasHeroBody: Boolean(document.querySelector('.hero-body')),
            hasHeroMain: Boolean(document.querySelector('.hero.hero-main')),
            containerTop: document.querySelector('.subpage-container')?.getBoundingClientRect().top
        };
    }""")
    print('student-timetable.html:', tt_check)
    page.screenshot(path='tools/verify_timetable_desktop.png')

    # 5. Mobile 375px departments
    page.set_viewport_size({'width': 375, 'height': 812})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student')
    page.wait_for_timeout(1000)
    page.screenshot(path='tools/verify_departments_mobile_375.png')

    # 6. Mobile 375px department hub
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student')
    page.wait_for_timeout(1000)
    page.screenshot(path='tools/verify_department_hub_mobile_375.png')

    print("ALL PLAYWRIGHT TESTS EXECUTED SUCCESSFULLY!")
    browser.close()
