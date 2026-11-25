import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

async def test_white_navbar():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        
        # 1. Desktop Test on student-lost-found.html (Page WITH green hero)
        print("=== 1. Desktop (1280px) on student-lost-found.html ===")
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        info_lost = await page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const title = nb.querySelector('.ngis-nav-brand-title');
            const sub = nb.querySelector('.ngis-nav-brand-sub');
            const search = nb.querySelector('.ngis-nav-search-wrap');
            const input = nb.querySelector('.ngis-nav-search-input');
            const calBtn = nb.querySelector('#ngisDesktopCalBtn');
            const notifBtn = nb.querySelector('#ngisDesktopNotifBtn');
            const quickBtn = nb.querySelector('#ngisDesktopQuickBtn');
            const profile = nb.querySelector('#ngisDesktopProfileBtn');
            
            const nbStyle = window.getComputedStyle(nb);
            const titleStyle = window.getComputedStyle(title);
            const searchStyle = window.getComputedStyle(search);
            const inputStyle = window.getComputedStyle(input);
            const btnStyle = window.getComputedStyle(calBtn);
            
            return {
                navbarBg: nbStyle.backgroundColor,
                navbarBorderBottom: nbStyle.borderBottomColor,
                titleColor: titleStyle.color,
                searchBg: searchStyle.backgroundColor,
                searchBorder: searchStyle.borderColor,
                inputColor: inputStyle.color,
                btnColor: btnStyle.color,
                navbarHeight: nb.offsetHeight
            };
        }""")
        print("Lost & Found Navbar:", info_lost)
        assert info_lost['navbarBg'] == "rgb(255, 255, 255)", f"Expected white navbar, got: {info_lost['navbarBg']}"
        assert info_lost['titleColor'] == "rgb(30, 41, 59)", f"Expected dark title color, got: {info_lost['titleColor']}"
        assert info_lost['searchBg'] == "rgb(247, 249, 247)", f"Expected #F7F9F7 search bg, got: {info_lost['searchBg']}"
        assert info_lost['inputColor'] == "rgb(41, 53, 46)", f"Expected dark input color, got: {info_lost['inputColor']}"
        
        shot1 = os.path.join(ARTIFACT_DIR, "white_navbar_desktop_hero.png")
        await page.screenshot(path=shot1)
        print("Saved:", shot1)
        
        # 2. Desktop Test on student-profile.html (Page WITHOUT green hero)
        print("\n=== 2. Desktop (1280px) on student-profile.html ===")
        await page.goto("http://127.0.0.1:3000/pages/student/student-profile.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        info_profile = await page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const title = nb.querySelector('.ngis-nav-brand-title');
            const nbStyle = window.getComputedStyle(nb);
            const titleStyle = window.getComputedStyle(title);
            return {
                navbarBg: nbStyle.backgroundColor,
                titleColor: titleStyle.color,
                navbarHeight: nb.offsetHeight
            };
        }""")
        print("Profile Navbar:", info_profile)
        assert info_profile['navbarBg'] == "rgb(255, 255, 255)", f"Expected white navbar, got: {info_profile['navbarBg']}"
        assert info_profile['titleColor'] == "rgb(30, 41, 59)", f"Expected dark title, got: {info_profile['titleColor']}"
        
        shot2 = os.path.join(ARTIFACT_DIR, "white_navbar_desktop_profile.png")
        await page.screenshot(path=shot2)
        print("Saved:", shot2)
        
        # 3. Tablet Test (820px)
        print("\n=== 3. Tablet (820px) on student-lost-found.html ===")
        await page.set_viewport_size({"width": 820, "height": 1024})
        await page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        info_tablet = await page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const collapseBtn = document.getElementById('navSidebarCollapseBtn');
            const btnStyle = collapseBtn ? window.getComputedStyle(collapseBtn) : null;
            const nbStyle = window.getComputedStyle(nb);
            return {
                navbarBg: nbStyle.backgroundColor,
                collapseBtnDisplay: btnStyle ? btnStyle.display : 'none',
                collapseBtnAction: collapseBtn ? collapseBtn.getAttribute('data-action') : null,
                navbarWidth: nb.offsetWidth
            };
        }""")
        print("Tablet Navbar:", info_tablet)
        assert info_tablet['navbarBg'] == "rgb(255, 255, 255)", f"Expected white navbar, got: {info_tablet['navbarBg']}"
        assert info_tablet['collapseBtnDisplay'] != "none", f"Hamburger button should be visible on tablet, got: {info_tablet['collapseBtnDisplay']}"
        
        shot3 = os.path.join(ARTIFACT_DIR, "white_navbar_tablet.png")
        await page.screenshot(path=shot3)
        print("Saved:", shot3)
        
        # 4. Mobile Test (375px)
        print("\n=== 4. Mobile (375px) on student-lost-found.html ===")
        await page.set_viewport_size({"width": 375, "height": 667})
        await page.wait_for_timeout(500)
        
        info_mobile = await page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const desktopRow = nb.querySelector('.ngis-nav-desktop-row');
            const mobileRow = nb.querySelector('.ngis-nav-mobile-row');
            const mobileMenuBtn = document.getElementById('ngisMobileMenuBtn');
            const mobileSearchBtn = document.getElementById('ngisMobileSearchBtn');
            const mobileCalBtn = document.getElementById('ngisMobileCalBtn');
            const mobileNotifBtn = document.getElementById('ngisMobileNotifBtn');
            const mobileProfileBtn = document.getElementById('ngisMobileProfileBtn');
            
            const nbStyle = window.getComputedStyle(nb);
            const dStyle = window.getComputedStyle(desktopRow);
            const mStyle = window.getComputedStyle(mobileRow);
            
            return {
                navbarBg: nbStyle.backgroundColor,
                desktopRowDisplay: dStyle.display,
                mobileRowDisplay: mStyle.display,
                hasMenuBtn: !!mobileMenuBtn,
                menuBtnAction: mobileMenuBtn ? mobileMenuBtn.getAttribute('data-action') : null,
                hasSearchBtn: !!mobileSearchBtn,
                hasCalBtn: !!mobileCalBtn,
                hasNotifBtn: !!mobileNotifBtn,
                hasProfileBtn: !!mobileProfileBtn,
                navbarHeight: nb.offsetHeight,
                scrollWidth: document.documentElement.scrollWidth,
                clientWidth: document.documentElement.clientWidth
            };
        }""")
        print("Mobile Navbar:", info_mobile)
        assert info_mobile['navbarBg'] == "rgb(255, 255, 255)", f"Expected white navbar, got: {info_mobile['navbarBg']}"
        assert info_mobile['desktopRowDisplay'] == "none", "Desktop row should be hidden on mobile"
        assert info_mobile['mobileRowDisplay'] == "flex", "Mobile row should be flex on mobile"
        assert info_mobile['hasMenuBtn'] is True, "Mobile hamburger menu button must exist"
        assert info_mobile['menuBtnAction'] == "toggle-sidebar", "Menu button must have data-action='toggle-sidebar'"
        assert info_mobile['scrollWidth'] <= info_mobile['clientWidth'] + 1, "No horizontal overflow allowed"
        
        shot4 = os.path.join(ARTIFACT_DIR, "white_navbar_mobile_375.png")
        await page.screenshot(path=shot4)
        print("Saved:", shot4)
        
        # Test mobile search toggle
        print("\n=== 5. Mobile Search Toggle ===")
        await page.click("#ngisMobileSearchBtn")
        await page.wait_for_timeout(300)
        panel_open = await page.evaluate("""() => {
            const panel = document.getElementById('ngisMobileSearchPanel');
            return panel && panel.classList.contains('is-open');
        }""")
        print("Mobile Search Panel open:", panel_open)
        assert panel_open is True, "Search panel should open on tap"
        shot5 = os.path.join(ARTIFACT_DIR, "white_navbar_mobile_search_open.png")
        await page.screenshot(path=shot5)
        print("Saved:", shot5)
        
        # 6. Ultra-compact mobile test (320px)
        print("\n=== 6. Mobile Small (320px) ===")
        await page.set_viewport_size({"width": 320, "height": 568})
        await page.wait_for_timeout(300)
        overflow_320 = await page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        print("320px No Overflow:", overflow_320)
        assert overflow_320 is True, "320px should have no horizontal overflow"
        shot6 = os.path.join(ARTIFACT_DIR, "white_navbar_mobile_320.png")
        await page.screenshot(path=shot6)
        print("Saved:", shot6)
        
        # 7. Check modal with white navbar
        print("\n=== 7. Modal Open with White Navbar Background ===")
        await page.set_viewport_size({"width": 1280, "height": 800})
        await page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        await page.evaluate("window.openReportModal && window.openReportModal('lost')")
        await page.wait_for_selector("#reportModal.show, #reportModal.open", state="visible", timeout=5000)
        await page.wait_for_timeout(400)
        shot7 = os.path.join(ARTIFACT_DIR, "white_navbar_modal_open.png")
        await page.screenshot(path=shot7)
        print("Saved:", shot7)
        
        await browser.close()
        print("\nALL 7 WHITE NAVBAR & RESPONSIVENESS TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    asyncio.run(test_white_navbar())
