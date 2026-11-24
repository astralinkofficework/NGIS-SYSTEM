import os
import time
from playwright.sync_api import sync_playwright

VIEWPORTS = [
    (320, 568, 'mobile_320'),
    (375, 667, 'mobile_375'),
    (390, 844, 'mobile_390'),
    (430, 932, 'mobile_430'),
    (768, 1024, 'tablet_768'),
    (1024, 768, 'tablet_1024'),
    (1440, 900, 'desktop_1440'),
    (1920, 1080, 'desktop_1920')
]

def run_tests():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # Test 1: Desktop basic load and tab navigation
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        
        console_errors = []
        page.on('console', lambda msg: console_errors.append(msg.text) if msg.type == 'error' else None)
        page.on('pageerror', lambda err: console_errors.append(str(err)))
        
        page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
        page.wait_for_timeout(1000)
        
        print('1. Page loaded. Console errors:', console_errors)
        assert len(console_errors) == 0, f"Found console errors: {console_errors}"
        
        # Verify Account Security is completely removed
        security_tab = page.query_selector('#pf2TabSecurity')
        security_pane = page.query_selector('#pf2PaneSecurity')
        print('Security tab exists?', security_tab is not None)
        print('Security pane exists?', security_pane is not None)
        assert security_tab is None, "Security tab should be removed"
        assert security_pane is None, "Security pane should be removed"
        
        # Verify Activity Logs tab exists
        activity_tab = page.query_selector('#pf2TabActivity')
        activity_pane = page.query_selector('#pf2PaneActivity')
        assert activity_tab is not None, "Activity tab must exist"
        assert activity_pane is not None, "Activity pane must exist"
        print('Activity tab & pane exist: YES')
        
        # Switch to Activity tab
        page.click('#pf2TabActivity')
        page.wait_for_timeout(800)
        
        timeline_items = page.query_selector_all('.pf2-timeline-item')
        print(f'Timeline items loaded on Activity tab: {len(timeline_items)}')
        assert len(timeline_items) > 0, "Activity timeline items should be loaded"
        
        page.screenshot(path='tools/profile_desktop_activity.png')
        print('Saved tools/profile_desktop_activity.png')
        
        # Test Date Filter with results
        date_input = page.locator('#pf2ActivityDate')
        date_input.fill('2026-11-23')
        page.click('#pf2ActivityRefresh')
        page.wait_for_timeout(600)
        filtered_items = page.query_selector_all('.pf2-timeline-item')
        print(f'Timeline items for 2026-11-23: {len(filtered_items)}')
        page.screenshot(path='tools/profile_desktop_filtered.png')
        
        # Test Date Filter with NO results -> triggers Empty State
        date_input.fill('2020-01-01')
        page.click('#pf2ActivityRefresh')
        page.wait_for_timeout(600)
        empty_visible = page.locator('#pf2ActivityEmpty').is_visible()
        print('Empty state visible for 2020-01-01?', empty_visible)
        assert empty_visible, "Empty state should be visible when 0 logs found"
        page.screenshot(path='tools/profile_desktop_empty_state.png')
        
        # Click reset filters from empty state
        page.click('#pf2ActivityResetFilters')
        page.wait_for_timeout(600)
        reloaded_items = page.query_selector_all('.pf2-timeline-item')
        print(f'Items after reset filters: {len(reloaded_items)}')
        assert len(reloaded_items) > 0, "Items should reload after reset filters"
        
        # Test Personal info tab & save
        page.click('#pf2TabPersonal')
        page.wait_for_timeout(400)
        page.screenshot(path='tools/profile_desktop_personal.png')
        
        # Open crop modal with dummy image
        page.evaluate('''() => {
            const input = document.getElementById('pf2AvatarInput');
            const dt = new DataTransfer();
            const c = document.createElement('canvas');
            c.width = 60; c.height = 60;
            const ctx = c.getContext('2d');
            ctx.fillStyle = '#176B45';
            ctx.fillRect(0,0,60,60);
            c.toBlob(blob => {
                const file = new File([blob], 'avatar_test.png', { type: 'image/png' });
                dt.items.add(file);
                input.files = dt.files;
                input.dispatchEvent(new Event('change', { bubbles: true }));
            });
        }''')
        page.wait_for_timeout(600)
        
        modal = page.locator('#pf2AvatarModal')
        is_hidden = modal.get_attribute('hidden')
        print('Avatar crop modal open?', is_hidden is None)
        assert is_hidden is None, "Modal should be visible after file selection"
        page.screenshot(path='tools/profile_desktop_crop_modal.png')
        print('Saved tools/profile_desktop_crop_modal.png')
        
        # Save picture from modal
        page.click('#pf2SaveCropBtn')
        page.wait_for_timeout(1000)
        
        # Check that modal closed and avatar updated
        modal_hidden_after = page.locator('#pf2AvatarModal').get_attribute('hidden')
        print('Modal closed after save?', modal_hidden_after is not None)
        assert modal_hidden_after is not None, "Modal should be hidden after save"
        
        avatar_src = page.locator('#pf2Avatar').get_attribute('src')
        print('Updated avatar src:', avatar_src)
        assert 'avatar_' in avatar_src or '/assets/uploads/avatars/' in avatar_src, f"Avatar src should point to uploaded avatar: {avatar_src}"
        
        # Check topbar avatar sync
        topbar_avatar = page.locator('#htbProfile img').get_attribute('src')
        print('Topbar avatar src:', topbar_avatar)
        
        # Test responsive layouts & check for horizontal overflow across viewports
        for w, h, name in VIEWPORTS:
            p_resp = browser.new_page(viewport={'width': w, 'height': h})
            p_resp.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
            p_resp.wait_for_timeout(500)
            
            overflow = p_resp.evaluate('''() => {
                const scrollW = document.documentElement.scrollWidth;
                const clientW = document.documentElement.clientWidth;
                return {
                    scrollWidth: scrollW,
                    clientWidth: clientW,
                    hasOverflow: scrollW > clientW
                };
            }''')
            print(f'Viewport {name} ({w}x{h}): overflow={overflow["hasOverflow"]}, scrollW={overflow["scrollWidth"]}, clientW={overflow["clientWidth"]}')
            assert not overflow['hasOverflow'], f"Horizontal overflow detected at {name}: scrollW={overflow['scrollWidth']} > clientW={overflow['clientWidth']}"
            
            p_resp.screenshot(path=f'tools/profile_{name}.png')
            p_resp.close()
            
        print('All 8 viewports verified with zero horizontal overflow!')
        browser.close()

if __name__ == '__main__':
    run_tests()
