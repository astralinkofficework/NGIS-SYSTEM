from playwright.sync_api import sync_playwright
import shutil, os

artifact_dir = r'C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536'

with sync_playwright() as p:
    browser = p.chromium.launch()

    # ════════════════════════════════════════════════════════
    # 1. student-notifications.html
    # ════════════════════════════════════════════════════════
    print('Testing student-notifications.html...')
    page_notif = browser.new_page(viewport={'width': 1440, 'height': 900})
    page_notif.goto('http://127.0.0.1:3000/pages/student/student-notifications.html', wait_until='networkidle')
    page_notif.wait_for_timeout(600)

    # 1. Assert hero-body is removed
    herobody_count = page_notif.locator('.hero-body').count()
    print(f'Notifications .hero-body count: {herobody_count}')
    assert herobody_count == 0, f'Expected 0 .hero-body, found {herobody_count}!'

    # 2. Check hero banner box & classes
    hero = page_notif.locator('#heroBanner').first
    hero_classes = hero.get_attribute('class')
    hero_box = hero.bounding_box()
    print(f'Hero classes: {hero_classes}')
    print(f'Hero box: {hero_box}')
    assert 'hero-subpage-strip' in hero_classes, 'Expected hero-subpage-strip class'
    assert hero_box['height'] == 110.0, f'Expected height 110px, got {hero_box["height"]}'

    # 3. Check subpage container overlap
    subpage = page_notif.locator('.subpage-container').first.bounding_box()
    hero_bottom = hero_box['y'] + hero_box['height']
    overlap_desktop = hero_bottom - subpage['y']
    print(f'Hero bottom: {hero_bottom:.2f}px, Subpage top: {subpage["y"]:.2f}px, Overlap: {overlap_desktop:.2f}px')

    # 4. Overflow check
    no_h_scroll = page_notif.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')
    assert no_h_scroll, 'Horizontal scroll detected on notifications desktop!'

    page_notif.screenshot(path='notif_no_herobody_desktop.png')
    shutil.copy('notif_no_herobody_desktop.png', os.path.join(artifact_dir, 'notif_no_herobody_desktop.png'))

    # Tablet view
    page_notif.set_viewport_size({'width': 768, 'height': 1024})
    page_notif.wait_for_timeout(300)
    assert page_notif.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Tablet overflow!'
    page_notif.screenshot(path='notif_no_herobody_tablet.png')
    shutil.copy('notif_no_herobody_tablet.png', os.path.join(artifact_dir, 'notif_no_herobody_tablet.png'))

    # Mobile view
    page_notif.set_viewport_size({'width': 375, 'height': 812})
    page_notif.wait_for_timeout(300)
    assert page_notif.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Mobile overflow!'
    page_notif.screenshot(path='notif_no_herobody_mobile.png')
    shutil.copy('notif_no_herobody_mobile.png', os.path.join(artifact_dir, 'notif_no_herobody_mobile.png'))
    page_notif.close()
    print('student-notifications.html PASSED!')

    # ════════════════════════════════════════════════════════
    # 2. student-profile.html
    # ════════════════════════════════════════════════════════
    print('\nTesting student-profile.html...')
    page_prof = browser.new_page(viewport={'width': 1440, 'height': 900})
    page_prof.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page_prof.wait_for_timeout(600)

    # 1. Assert hero-body is removed
    herobody_prof_count = page_prof.locator('.hero-body').count()
    print(f'Profile .hero-body count: {herobody_prof_count}')
    assert herobody_prof_count == 0, f'Expected 0 .hero-body on profile, found {herobody_prof_count}!'

    # 2. Check hero banner box & classes
    hero_p = page_prof.locator('#heroBanner').first
    hero_p_classes = hero_p.get_attribute('class')
    hero_p_box = hero_p.bounding_box()
    print(f'Profile Hero classes: {hero_p_classes}')
    print(f'Profile Hero box: {hero_p_box}')
    assert 'hero-subpage-strip' in hero_p_classes, 'Expected hero-subpage-strip class'
    assert hero_p_box['height'] == 110.0, f'Expected height 110px, got {hero_p_box["height"]}'

    # 3. Check cards top alignment
    left_card = page_prof.locator('.pf2-card.pf2-identity').bounding_box()
    right_card = page_prof.locator('.pf2-main-card').bounding_box()
    top_diff = abs(left_card['y'] - right_card['y'])
    print(f'Left card top: {left_card["y"]:.2f}px, Right card top: {right_card["y"]:.2f}px, Diff: {top_diff:.2f}px')
    assert top_diff <= 1.0, f'Cards not aligned! diff={top_diff}'

    hero_p_bottom = hero_p_box['y'] + hero_p_box['height']
    overlap_p = hero_p_bottom - left_card['y']
    print(f'Profile Overlap amount: {overlap_p:.2f}px')

    # 4. Overflow check
    assert page_prof.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Profile desktop overflow!'

    page_prof.screenshot(path='profile_no_herobody_desktop.png')
    shutil.copy('profile_no_herobody_desktop.png', os.path.join(artifact_dir, 'profile_no_herobody_desktop.png'))

    # Test Tab Switching
    page_prof.click('#pf2TabAcademic')
    page_prof.wait_for_timeout(300)
    assert page_prof.locator('#pf2PaneAcademic').is_visible(), 'Academic pane not visible'

    page_prof.click('#pf2TabActivity')
    page_prof.wait_for_timeout(400)
    assert page_prof.locator('#pf2PaneActivity').is_visible(), 'Activity pane not visible'

    page_prof.click('#pf2TabPersonal')
    page_prof.wait_for_timeout(200)

    # Tablet view
    page_prof.set_viewport_size({'width': 768, 'height': 1024})
    page_prof.wait_for_timeout(300)
    assert page_prof.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Profile tablet overflow!'
    page_prof.screenshot(path='profile_no_herobody_tablet.png')
    shutil.copy('profile_no_herobody_tablet.png', os.path.join(artifact_dir, 'profile_no_herobody_tablet.png'))

    # Mobile view
    page_prof.set_viewport_size({'width': 375, 'height': 812})
    page_prof.wait_for_timeout(300)
    assert page_prof.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Profile mobile overflow!'
    page_prof.screenshot(path='profile_no_herobody_mobile.png')
    shutil.copy('profile_no_herobody_mobile.png', os.path.join(artifact_dir, 'profile_no_herobody_mobile.png'))

    page_prof.close()
    browser.close()
    print('\nALL CHECKS PASSED FLAWLESSLY ON BOTH PAGES!')
