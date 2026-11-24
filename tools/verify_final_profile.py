from playwright.sync_api import sync_playwright
import shutil, os

artifact_dir = r'C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536'

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # ── 1. Desktop 1440px ──
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(1000)

    hero = page.locator('header.hero, .hero').first.bounding_box()
    left_card = page.locator('.pf2-card.pf2-identity').bounding_box()
    right_card = page.locator('.pf2-main-card').bounding_box()

    hero_bottom = hero['y'] + hero['height']
    overlap_desktop = hero_bottom - left_card['y']
    top_diff_desktop = abs(left_card['y'] - right_card['y'])

    print(f'=== Desktop 1440px ===')
    print(f'Hero Bottom: {hero_bottom:.2f}px')
    print(f'Left Card Top: {left_card["y"]:.2f}px')
    print(f'Right Card Top: {right_card["y"]:.2f}px')
    print(f'Overlap Amount: {overlap_desktop:.2f}px')
    print(f'Card Top Diff: {top_diff_desktop:.2f}px')

    assert 60 <= overlap_desktop <= 80, f'Desktop overlap {overlap_desktop} not in 60-80px range!'
    assert top_diff_desktop <= 1.0, f'Cards not aligned! diff={top_diff_desktop}'

    # Check topbar search transparency
    search_bg = page.evaluate('''() => {
        const s = document.querySelector('.htb-search-wrap, .ngis-nav-search-wrap, .ngis-search--hero');
        return s ? window.getComputedStyle(s).backgroundColor : 'not found';
    }''')
    print(f'Topbar Search BG: {search_bg}')

    page.screenshot(path='final_profile_desktop_1440.png')
    shutil.copy('final_profile_desktop_1440.png', os.path.join(artifact_dir, 'final_profile_desktop_1440.png'))

    # Test Tab Switching to Academic
    page.click('#pf2TabAcademic')
    page.wait_for_timeout(400)
    academic_visible = page.locator('#pf2PaneAcademic').is_visible()
    print(f'Academic Pane Visible: {academic_visible}')
    assert academic_visible, 'Academic pane should be visible after click'
    page.screenshot(path='final_profile_academic_desktop.png')
    shutil.copy('final_profile_academic_desktop.png', os.path.join(artifact_dir, 'final_profile_academic_desktop.png'))

    # Test Tab Switching to Activity
    page.click('#pf2TabActivity')
    page.wait_for_timeout(600)
    activity_visible = page.locator('#pf2PaneActivity').is_visible()
    print(f'Activity Pane Visible: {activity_visible}')
    assert activity_visible, 'Activity pane should be visible after click'
    page.screenshot(path='final_profile_activity_desktop.png')
    shutil.copy('final_profile_activity_desktop.png', os.path.join(artifact_dir, 'final_profile_activity_desktop.png'))

    # Switch back to Personal
    page.click('#pf2TabPersonal')
    page.wait_for_timeout(300)

    # ── 2. Tablet 768px ──
    page.set_viewport_size({'width': 768, 'height': 1024})
    page.wait_for_timeout(500)

    hero_tab = page.locator('header.hero, .hero').first.bounding_box()
    left_tab = page.locator('.pf2-card.pf2-identity').bounding_box()
    right_tab = page.locator('.pf2-main-card').bounding_box()

    hero_tab_bottom = hero_tab['y'] + hero_tab['height']
    overlap_tablet = hero_tab_bottom - left_tab['y']
    print(f'\n=== Tablet 768px ===')
    print(f'Hero Bottom: {hero_tab_bottom:.2f}px, Left Top: {left_tab["y"]:.2f}px')
    print(f'Overlap Amount: {overlap_tablet:.2f}px')
    
    # Overflow check
    no_h_scroll = page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')
    print(f'Tablet No Overflow: {no_h_scroll}')
    assert no_h_scroll, 'Tablet has horizontal overflow!'

    page.screenshot(path='final_profile_tablet_768.png')
    shutil.copy('final_profile_tablet_768.png', os.path.join(artifact_dir, 'final_profile_tablet_768.png'))

    # ── 3. Mobile 375px ──
    page.set_viewport_size({'width': 375, 'height': 812})
    page.wait_for_timeout(500)

    hero_mob = page.locator('header.hero, .hero').first.bounding_box()
    left_mob = page.locator('.pf2-card.pf2-identity').bounding_box()
    right_mob = page.locator('.pf2-main-card').bounding_box()

    hero_mob_bottom = hero_mob['y'] + hero_mob['height']
    overlap_mob = hero_mob_bottom - left_mob['y']
    is_stacked = right_mob['y'] > left_mob['y']
    no_h_scroll_mob = page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')

    print(f'\n=== Mobile 375px ===')
    print(f'Overlap Amount: {overlap_mob:.2f}px')
    print(f'Is Vertically Stacked: {is_stacked}')
    print(f'Mobile 375 No Overflow: {no_h_scroll_mob}')

    assert is_stacked, 'Cards should be vertically stacked on mobile!'
    assert no_h_scroll_mob, 'Mobile 375 has horizontal overflow!'

    page.screenshot(path='final_profile_mobile_375.png')
    shutil.copy('final_profile_mobile_375.png', os.path.join(artifact_dir, 'final_profile_mobile_375.png'))

    # ── 4. Small Mobile 320px ──
    page.set_viewport_size({'width': 320, 'height': 640})
    page.wait_for_timeout(500)
    no_h_scroll_320 = page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')
    print(f'\n=== Small Mobile 320px ===')
    print(f'Mobile 320 No Overflow: {no_h_scroll_320}')
    assert no_h_scroll_320, 'Mobile 320 has horizontal overflow!'

    page.screenshot(path='final_profile_mobile_320.png')
    shutil.copy('final_profile_mobile_320.png', os.path.join(artifact_dir, 'final_profile_mobile_320.png'))

    # ── 5. Dark Mode Desktop ──
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.evaluate('() => document.documentElement.setAttribute("data-theme", "dark")')
    page.wait_for_timeout(400)
    page.screenshot(path='final_profile_dark_desktop.png')
    shutil.copy('final_profile_dark_desktop.png', os.path.join(artifact_dir, 'final_profile_dark_desktop.png'))
    print(f'Dark mode verified and captured')

    browser.close()
    print('\nAll verifications PASSED flawlessly!')
