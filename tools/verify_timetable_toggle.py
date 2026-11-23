from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # ── Test Desktop 1440 ──
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html', wait_until='networkidle')
    page.wait_for_timeout(600)
    
    # Initial state check
    state1 = page.evaluate('''() => {
        const groups = document.querySelectorAll('.wktt-day-group');
        const rows = document.querySelectorAll('.wktt-row');
        const topBtn = document.getElementById('wkttTopToggleBtn');
        const btmBtn = document.getElementById('wkttToggleBtn');
        return {
            groups: groups.length,
            rows: rows.length,
            topBtnText: topBtn ? topBtn.innerText.trim() : null,
            btmBtnText: btmBtn ? btmBtn.innerText.replace(/\\n/g, ' ').trim() : null,
            btmAria: btmBtn ? btmBtn.getAttribute('aria-expanded') : null
        };
    }''')
    print('Initial Desktop State (Collapsed):', state1)
    page.screenshot(path='tools/timetable_desktop_collapsed.png')
    
    # Click Show More
    page.click('#wkttToggleBtn')
    page.wait_for_timeout(400)
    
    state2 = page.evaluate('''() => {
        const groups = document.querySelectorAll('.wktt-day-group');
        const rows = document.querySelectorAll('.wktt-row');
        const topBtn = document.getElementById('wkttTopToggleBtn');
        const btmBtn = document.getElementById('wkttToggleBtn');
        return {
            groups: groups.length,
            rows: rows.length,
            topBtnText: topBtn ? topBtn.innerText.trim() : null,
            btmBtnText: btmBtn ? btmBtn.innerText.replace(/\\n/g, ' ').trim() : null,
            btmAria: btmBtn ? btmBtn.getAttribute('aria-expanded') : null
        };
    }''')
    print('Expanded Desktop State:', state2)
    page.screenshot(path='tools/timetable_desktop_expanded.png')
    
    # Click Show Less from top button
    page.click('#wkttTopToggleBtn')
    page.wait_for_timeout(400)
    
    state3 = page.evaluate('''() => {
        const groups = document.querySelectorAll('.wktt-day-group');
        const rows = document.querySelectorAll('.wktt-row');
        const btmBtn = document.getElementById('wkttToggleBtn');
        return {
            groups: groups.length,
            rows: rows.length,
            btmBtnText: btmBtn ? btmBtn.innerText.replace(/\\n/g, ' ').trim() : null
        };
    }''')
    print('Collapsed after clicking Top Show Less:', state3)
    
    # Test Day Header Accordion Toggle
    page.click('.wktt-day-head.is-clickable')
    page.wait_for_timeout(200)
    accState1 = page.evaluate('''() => {
        const group = document.querySelector('.wktt-day-group');
        const visibleRows = Array.from(group.querySelectorAll('.wktt-row')).filter(r => window.getComputedStyle(r).display !== 'none');
        return {
            isCollapsed: group.classList.contains('is-collapsed'),
            visibleRows: visibleRows.length
        };
    }''')
    print('Accordion Collapse Day 1:', accState1)
    
    # Click again to expand Day 1
    page.click('.wktt-day-head.is-clickable')
    page.wait_for_timeout(200)
    accState2 = page.evaluate('''() => {
        const group = document.querySelector('.wktt-day-group');
        const visibleRows = Array.from(group.querySelectorAll('.wktt-row')).filter(r => window.getComputedStyle(r).display !== 'none');
        return {
            isCollapsed: group.classList.contains('is-collapsed'),
            visibleRows: visibleRows.length
        };
    }''')
    print('Accordion Expand Day 1:', accState2)
    
    page.close()
    
    # ── Test Mobile 375 ──
    mobile_page = browser.new_page(viewport={'width': 375, 'height': 812})
    mobile_page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html', wait_until='networkidle')
    mobile_page.wait_for_timeout(600)
    mobile_page.screenshot(path='tools/timetable_mobile_collapsed.png')
    
    mobile_page.click('#wkttToggleBtn')
    mobile_page.wait_for_timeout(400)
    mobile_page.screenshot(path='tools/timetable_mobile_expanded.png')
    
    mobile_state = mobile_page.evaluate('''() => {
        const groups = document.querySelectorAll('.wktt-day-group');
        const rows = document.querySelectorAll('.wktt-row');
        return { groups: groups.length, rows: rows.length };
    }''')
    print('Mobile Expanded State:', mobile_state)
    mobile_page.close()
    
    # ── Test Tablet 768 ──
    tablet_page = browser.new_page(viewport={'width': 768, 'height': 1024})
    tablet_page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html', wait_until='networkidle')
    tablet_page.wait_for_timeout(600)
    tablet_page.screenshot(path='tools/timetable_tablet_collapsed.png')
    tablet_page.close()
    
    browser.close()
    print('ALL TIMETABLE VERIFICATIONS COMPLETE!')
