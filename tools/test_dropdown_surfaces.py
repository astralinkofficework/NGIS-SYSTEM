from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    
    # 1. Search dropdown
    page.click('#ngisGlobalSearchInput')
    page.wait_for_timeout(300)
    search_info = page.evaluate("""() => {
        const dd = document.getElementById('ngisSearchDropdown');
        if (!dd) return { found: false };
        const cs = window.getComputedStyle(dd);
        return {
            found: true,
            visible: dd.classList.contains('is-open') || dd.offsetHeight > 0,
            bg: cs.backgroundColor,
            border: cs.border,
            boxShadow: cs.boxShadow
        };
    }""")
    print("Search dropdown:", search_info)
    
    # Click outside to dismiss search
    page.click('body', position={'x': 10, 'y': 500})
    page.wait_for_timeout(200)
    
    # 2. Notifications panel
    page.click('#ngisDesktopNotifBtn')
    page.wait_for_timeout(300)
    notif_info = page.evaluate("""() => {
        const p = document.getElementById('ngisNavNotifPanel');
        if (!p) return { found: false };
        const cs = window.getComputedStyle(p);
        return {
            found: true,
            visible: p.style.display !== 'none' && p.offsetHeight > 0,
            bg: cs.backgroundColor,
            border: cs.border,
            boxShadow: cs.boxShadow
        };
    }""")
    print("Notif panel:", notif_info)
    
    # Click outside
    page.click('body', position={'x': 10, 'y': 500})
    page.wait_for_timeout(200)
    
    # 3. Profile dropdown
    page.click('#ngisNavProfileChip')
    page.wait_for_timeout(300)
    profile_info = page.evaluate("""() => {
        const p = document.getElementById('ngisNavAccountPanel');
        if (!p) return { found: false };
        const cs = window.getComputedStyle(p);
        return {
            found: true,
            visible: p.style.display !== 'none' && p.offsetHeight > 0,
            bg: cs.backgroundColor,
            border: cs.border,
            boxShadow: cs.boxShadow
        };
    }""")
    print("Profile panel:", profile_info)
    
    b.close()
