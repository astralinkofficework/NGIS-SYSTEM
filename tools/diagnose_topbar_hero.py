from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    # 1. Attendance page
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(1000)
    
    attendance_data = page.evaluate("""() => {
        const nb = document.querySelector('.ngis-navbar');
        const hero = document.querySelector('.hero, #heroBanner');
        const logoName = document.querySelector('.ngis-navbar-school-name');
        const searchInput = document.querySelector('.ngis-search-input');
        const profileName = document.querySelector('.ngis-profile-name');
        const calBtn = document.querySelector('#ngisNavCalendarBtn');
        const notifBtn = document.querySelector('#ngisNavNotifBtn');
        
        return {
            nb_pos: nb ? {
                rect: nb.getBoundingClientRect(),
                bg: window.getComputedStyle(nb).backgroundColor,
                color: window.getComputedStyle(nb).color,
            } : null,
            hero_pos: hero ? {
                rect: hero.getBoundingClientRect(),
                bg: window.getComputedStyle(hero).backgroundColor,
                class: hero.className
            } : null,
            logoName: logoName ? {
                text: logoName.textContent,
                color: window.getComputedStyle(logoName).color
            } : null,
            searchInput: searchInput ? {
                color: window.getComputedStyle(searchInput).color,
                bg: window.getComputedStyle(searchInput).backgroundColor,
                border: window.getComputedStyle(searchInput).borderColor
            } : null,
            profileName: profileName ? {
                text: profileName.textContent,
                color: window.getComputedStyle(profileName).color
            } : null,
            calBtn: calBtn ? {
                color: window.getComputedStyle(calBtn).color
            } : null,
            notifBtn: notifBtn ? {
                color: window.getComputedStyle(notifBtn).color
            } : null
        };
    }""")
    print("=== ATTENDANCE ===")
    print(json.dumps(attendance_data, indent=2))
    
    # 2. Announcements page
    page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(1000)
    
    ann_data = page.evaluate("""() => {
        const nb = document.querySelector('.ngis-navbar');
        const hero = document.querySelector('.hero, #heroBanner');
        const heroBody = document.querySelector('.hero-body');
        const heroTitle = document.querySelector('.hero-title');
        const portal = document.querySelector('#annPortal');
        
        return {
            nb: nb ? {
                rect: nb.getBoundingClientRect(),
                bg: window.getComputedStyle(nb).backgroundColor,
                color: window.getComputedStyle(nb).color,
            } : null,
            hero: hero ? {
                rect: hero.getBoundingClientRect(),
                display: window.getComputedStyle(hero).display,
                bg: window.getComputedStyle(hero).backgroundColor,
                class: hero.className,
                innerHTML: hero.innerHTML.slice(0, 200)
            } : null,
            heroBody: heroBody ? {
                rect: heroBody.getBoundingClientRect(),
                display: window.getComputedStyle(heroBody).display,
                bg: window.getComputedStyle(heroBody).backgroundColor
            } : null,
            heroTitle: heroTitle ? {
                text: heroTitle.textContent,
                color: window.getComputedStyle(heroTitle).color,
                bg: window.getComputedStyle(heroTitle).backgroundColor
            } : null,
            portal: portal ? {
                rect: portal.getBoundingClientRect(),
                marginTop: window.getComputedStyle(portal).marginTop
            } : null
        };
    }""")
    print("=== ANNOUNCEMENTS ===")
    print(json.dumps(ann_data, indent=2))

    browser.close()
