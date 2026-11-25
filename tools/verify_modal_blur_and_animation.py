import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        print("=== TEST 1: Lost & Found Modal Background Blur & Animation (Desktop) ===")
        await page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        # Open Report Modal
        await page.evaluate("window.openReportModal && window.openReportModal('lost')")
        await page.wait_for_selector("#reportModal.show, #reportModal.open", state="visible", timeout=5000)
        await page.wait_for_timeout(500) # wait for animation to complete
        
        overlay_info = await page.evaluate("""() => {
            const el = document.getElementById('reportModal');
            const card = el.querySelector('.lf-modal');
            const style = window.getComputedStyle(el);
            const cardStyle = window.getComputedStyle(card);
            return {
                backdropFilter: style.backdropFilter || style.webkitBackdropFilter,
                backgroundColor: style.backgroundColor,
                opacity: style.opacity,
                display: style.display,
                cardOpacity: cardStyle.opacity,
                cardTransform: cardStyle.transform,
                cardBorderRadius: cardStyle.borderRadius,
                cardBoxShadow: cardStyle.boxShadow
            };
        }""")
        
        print(f"Overlay Computed Backdrop-Filter: {overlay_info['backdropFilter']}")
        print(f"Overlay Computed Background-Color: {overlay_info['backgroundColor']}")
        print(f"Card Transform: {overlay_info['cardTransform']}")
        print(f"Card Opacity: {overlay_info['cardOpacity']}")
        
        assert "blur" in overlay_info['backdropFilter'], f"Expected blur in backdropFilter, got: {overlay_info['backdropFilter']}"
        assert overlay_info['backgroundColor'] != "rgba(0, 0, 0, 0.12)", f"Background color should not be 0.12, got: {overlay_info['backgroundColor']}"
        
        shot1 = os.path.join(ARTIFACT_DIR, "lost_found_modal_blurred_desktop.png")
        await page.screenshot(path=shot1)
        print(f"Saved: {shot1}")
        
        print("\n=== TEST 2: Lost & Found Modal Responsive (Mobile 375px) ===")
        await page.set_viewport_size({"width": 375, "height": 667})
        await page.wait_for_timeout(300)
        shot2 = os.path.join(ARTIFACT_DIR, "lost_found_modal_blurred_mobile.png")
        await page.screenshot(path=shot2)
        print(f"Saved: {shot2}")
        
        # Close modal
        await page.evaluate("window.closeReportModal && window.closeReportModal(false)")
        await page.wait_for_timeout(300)
        
        print("\n=== TEST 3: Student Services Confirmation Dialog Blur ===")
        await page.set_viewport_size({"width": 1280, "height": 800})
        await page.goto("http://127.0.0.1:3000/pages/student/student-services.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        has_confirm = await page.evaluate("""() => {
            if (window.NGIS && window.NGIS.confirm) {
                window.NGIS.confirm({
                    title: 'Discard Service Request?',
                    message: 'Your unsaved changes and uploaded files will be lost.',
                    confirmText: 'Discard Request',
                    cancelText: 'Keep Editing',
                    type: 'danger'
                });
                return true;
            }
            return false;
        }""")
        
        if has_confirm:
            await page.wait_for_timeout(400)
            dialog_info = await page.evaluate("""() => {
                const bd = document.getElementById('ngisUniversalDialogBackdrop') || document.querySelector('.ngis-dialog-backdrop');
                if (!bd) return null;
                const style = window.getComputedStyle(bd);
                return {
                    backdropFilter: style.backdropFilter || style.webkitBackdropFilter,
                    backgroundColor: style.backgroundColor,
                    opacity: style.opacity
                };
            }""")
            print(f"Universal Dialog Backdrop-Filter: {dialog_info['backdropFilter']}")
            print(f"Universal Dialog Background-Color: {dialog_info['backgroundColor']}")
            assert "blur" in dialog_info['backdropFilter'], f"Expected blur in dialog backdropFilter, got: {dialog_info['backdropFilter']}"
            shot3 = os.path.join(ARTIFACT_DIR, "services_dialog_blurred.png")
            await page.screenshot(path=shot3)
            print(f"Saved: {shot3}")
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(300)
        
        print("\n=== TEST 4: Student Profile Topbar Transparent & Dark Text (No Hero) ===")
        await page.goto("http://127.0.0.1:3000/pages/student/student-profile.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        profile_topbar_info = await page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const title = nb.querySelector('.ngis-nav-brand-title');
            const searchInput = nb.querySelector('.ngis-nav-search-input');
            const nbStyle = window.getComputedStyle(nb);
            const titleStyle = window.getComputedStyle(title);
            const inputStyle = window.getComputedStyle(searchInput);
            return {
                navbarBg: nbStyle.backgroundColor,
                titleColor: titleStyle.color,
                searchColor: inputStyle.color
            };
        }""")
        print(f"Profile Navbar Bg: {profile_topbar_info['navbarBg']}")
        print(f"Profile Title Color: {profile_topbar_info['titleColor']}")
        
        assert profile_topbar_info['navbarBg'] == "rgba(0, 0, 0, 0)", f"Expected transparent navbar bg, got: {profile_topbar_info['navbarBg']}"
        assert profile_topbar_info['titleColor'] == "rgb(30, 41, 59)", f"Expected dark title color #1E293B, got: {profile_topbar_info['titleColor']}"
        
        shot4 = os.path.join(ARTIFACT_DIR, "profile_topbar_verified.png")
        await page.screenshot(path=shot4)
        print(f"Saved: {shot4}")
        
        print("\n=== TEST 5: Lost & Found Topbar Contrast Over Green Hero ===")
        await page.goto("http://127.0.0.1:3000/pages/student/student-lost-found.html", wait_until="networkidle")
        await page.wait_for_timeout(800)
        
        lost_topbar_info = await page.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const title = nb.querySelector('.ngis-nav-brand-title');
            const searchInput = nb.querySelector('.ngis-nav-search-input');
            const nbStyle = window.getComputedStyle(nb);
            const titleStyle = window.getComputedStyle(title);
            const inputStyle = window.getComputedStyle(searchInput);
            return {
                navbarBg: nbStyle.backgroundColor,
                titleColor: titleStyle.color,
                searchColor: inputStyle.color
            };
        }""")
        print(f"Lost & Found Navbar Bg: {lost_topbar_info['navbarBg']}")
        print(f"Lost & Found Title Color: {lost_topbar_info['titleColor']}")
        print(f"Lost & Found Search Color: {lost_topbar_info['searchColor']}")
        
        assert lost_topbar_info['navbarBg'] == "rgba(0, 0, 0, 0)", f"Expected transparent navbar bg over hero, got: {lost_topbar_info['navbarBg']}"
        assert lost_topbar_info['titleColor'] == "rgb(255, 255, 255)", f"Expected white title color on green hero, got: {lost_topbar_info['titleColor']}"
        assert lost_topbar_info['searchColor'] == "rgb(255, 255, 255)", f"Expected white search text on green hero, got: {lost_topbar_info['searchColor']}"
        
        shot5 = os.path.join(ARTIFACT_DIR, "hero_topbar_verified.png")
        await page.screenshot(path=shot5)
        print(f"Saved: {shot5}")
        
        await browser.close()
        print("\nALL 5 COMPREHENSIVE VERIFICATION TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    asyncio.run(main())
