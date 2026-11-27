from playwright.sync_api import sync_playwright
import json

def test_portal(page, url, role):
    print(f"\n=======================================================")
    print(f"TESTING PORTAL: {role.upper()} ({url})")
    print(f"=======================================================")
    page.goto(url)
    page.wait_for_timeout(1000)
    
    # 1. Test Active Top-Level Item
    active_link = page.locator(".sidebar .nav-link.active:not(.nav-sub-link):not(.nav-nested-link)").first
    assert active_link.count() > 0, f"No active link found in {role}"
    
    active_text = active_link.inner_text().strip()
    active_style = page.evaluate("""(el) => {
        const cs = window.getComputedStyle(el);
        const label = el.querySelector('.nav-link-label') || el;
        const icon = el.querySelector('.nav-link-icon, .nav-icon, svg, [data-ngis-icon], i');
        const lcs = window.getComputedStyle(label);
        const ics = icon ? window.getComputedStyle(icon) : null;
        return {
            bg: cs.backgroundColor,
            color: cs.color,
            labelColor: lcs.color,
            labelWeight: lcs.fontWeight,
            iconColor: ics ? ics.color : null,
            opacity: cs.opacity,
            visibility: cs.visibility
        };
    }""", active_link.element_handle())
    
    print(f"1. Active Item ({active_text}):")
    print(f"   Background: {active_style['bg']} (Expected rgb(23, 107, 69))")
    print(f"   Label Color: {active_style['labelColor']} (Expected rgb(255, 255, 255))")
    print(f"   Icon Color: {active_style['iconColor']} (Expected rgb(255, 255, 255))")
    print(f"   Weight: {active_style['labelWeight']} (Expected 500, NO BOLD)")
    assert active_style['bg'] in ['rgb(23, 107, 69)', '#176B45'], f"Active bg mismatch: {active_style['bg']}"
    assert active_style['labelColor'] in ['rgb(255, 255, 255)', '#FFFFFF', '#ffffff'], f"Active label not white: {active_style['labelColor']}"
    assert active_style['iconColor'] in ['rgb(255, 255, 255)', '#FFFFFF', '#ffffff'], f"Active icon not white: {active_style['iconColor']}"
    assert active_style['labelWeight'] in ['500', '400'], f"Label weight bold violation: {active_style['labelWeight']}"
    
    # 2. Test Hover on Active Item (Must remain solid green & white, never vanish)
    active_link.hover()
    page.wait_for_timeout(150)
    active_hover_style = page.evaluate("""(el) => {
        const cs = window.getComputedStyle(el);
        const label = el.querySelector('.nav-link-label') || el;
        const icon = el.querySelector('.nav-link-icon, .nav-icon, svg, [data-ngis-icon], i');
        const lcs = window.getComputedStyle(label);
        const ics = icon ? window.getComputedStyle(icon) : null;
        return {
            bg: cs.backgroundColor,
            labelColor: lcs.color,
            iconColor: ics ? ics.color : null
        };
    }""", active_link.element_handle())
    print(f"2. Active Item on Hover:")
    print(f"   Background: {active_hover_style['bg']}")
    print(f"   Label Color: {active_hover_style['labelColor']} (Expected white)")
    print(f"   Icon Color: {active_hover_style['iconColor']} (Expected white)")
    assert active_hover_style['labelColor'] in ['rgb(255, 255, 255)', '#FFFFFF', '#ffffff'], "Active hover label vanished!"
    assert active_hover_style['iconColor'] in ['rgb(255, 255, 255)', '#FFFFFF', '#ffffff'], "Active hover icon vanished!"
    
    # 3. Test Inactive Top-Level Item Default & Hover
    # Move mouse away first
    page.mouse.move(500, 500)
    page.wait_for_timeout(100)
    
    inactive_link = page.locator(".sidebar .side-nav > .nav-group > .nav-link:not(.active)").first
    if inactive_link.count() > 0:
        inact_text = inactive_link.inner_text().strip()
        inact_default = page.evaluate("""(el) => {
            const cs = window.getComputedStyle(el);
            const label = el.querySelector('.nav-link-label') || el;
            const icon = el.querySelector('.nav-link-icon, .nav-icon, svg, [data-ngis-icon], i');
            const lcs = window.getComputedStyle(label);
            const ics = icon ? window.getComputedStyle(icon) : null;
            return {
                bg: cs.backgroundColor,
                labelColor: lcs.color,
                iconColor: ics ? ics.color : null,
                opacity: cs.opacity,
                visibility: cs.visibility
            };
        }""", inactive_link.element_handle())
        print(f"3. Inactive Item Default ({inact_text}):")
        print(f"   Background: {inact_default['bg']} (Expected transparent)")
        print(f"   Label Color: {inact_default['labelColor']} (Expected rgb(41, 53, 46))")
        print(f"   Icon Color: {inact_default['iconColor']}")
        assert inact_default['labelColor'] != inact_default['bg'], "Text and background are identical!"
        
        # Hover Inactive
        inactive_link.hover()
        page.wait_for_timeout(150)
        inact_hover = page.evaluate("""(el) => {
            const cs = window.getComputedStyle(el);
            const label = el.querySelector('.nav-link-label') || el;
            const icon = el.querySelector('.nav-link-icon, .nav-icon, svg, [data-ngis-icon], i');
            const lcs = window.getComputedStyle(label);
            const ics = icon ? window.getComputedStyle(icon) : null;
            return {
                bg: cs.backgroundColor,
                labelColor: lcs.color,
                iconColor: ics ? ics.color : null,
                transform: cs.transform
            };
        }""", inactive_link.element_handle())
        print(f"4. Inactive Item Hover:")
        print(f"   Background: {inact_hover['bg']} (Expected #F0F6F2 or subtle tint)")
        print(f"   Label Color: {inact_hover['labelColor']} (Expected visible dark green/charcoal)")
        print(f"   Icon Color: {inact_hover['iconColor']}")
        print(f"   Transform: {inact_hover['transform']}")
        assert inact_hover['labelColor'] != inact_hover['bg'], "Hover text and background are identical!"
        assert inact_hover['labelColor'] in ['rgb(23, 107, 69)', 'rgb(41, 53, 46)', '#176B45'], f"Unexpected hover text color: {inact_hover['labelColor']}"
        
        # Focus-Visible Inactive
        inactive_link.focus()
        page.wait_for_timeout(100)
        inact_focus = page.evaluate("""(el) => {
            const cs = window.getComputedStyle(el);
            return { outline: cs.outline };
        }""", inactive_link.element_handle())
        print(f"5. Inactive Item Keyboard Focus:")
        print(f"   Outline: {inact_focus['outline']}")
        assert "solid" in inact_focus['outline'], f"Focus outline missing: {inact_focus['outline']}"

    # 4. Test Subgroups (Collapsing and Expanding)
    subgroups = page.locator(".sidebar .nav-subgroup.collapsible")
    if subgroups.count() > 0:
        sg = subgroups.first
        label_btn = sg.locator(".nav-subgroup-label")
        links_box = sg.locator(".nav-subgroup-links")
        
        is_expanded_initial = "expanded" in (sg.get_attribute("class") or "")
        print(f"6. Subgroup initially expanded: {is_expanded_initial}")
        
        if not is_expanded_initial:
            # Check collapsed state: pointer-events: none, visibility: hidden
            collapsed_check = links_box.evaluate("""(el) => {
                const cs = window.getComputedStyle(el);
                return {
                    visibility: cs.visibility,
                    pointerEvents: cs.pointerEvents,
                    height: el.offsetHeight
                };
            }""")
            print(f"   Collapsed state: visibility={collapsed_check['visibility']}, pointerEvents={collapsed_check['pointerEvents']}, height={collapsed_check['height']}")
            assert collapsed_check['visibility'] == 'hidden', "Collapsed subgroup must have visibility: hidden"
            assert collapsed_check['pointerEvents'] == 'none', "Collapsed subgroup must have pointer-events: none"
            
            # Click to expand
            label_btn.click()
            page.wait_for_timeout(350)
            expanded_check = links_box.evaluate("""(el) => {
                const cs = window.getComputedStyle(el);
                return {
                    visibility: cs.visibility,
                    pointerEvents: cs.pointerEvents,
                    height: el.offsetHeight
                };
            }""")
            print(f"   Expanded state: visibility={expanded_check['visibility']}, pointerEvents={expanded_check['pointerEvents']}, height={expanded_check['height']}")
            assert expanded_check['visibility'] == 'visible', "Expanded subgroup must be visible"
            assert expanded_check['pointerEvents'] == 'auto', "Expanded subgroup must allow pointer events"
            assert expanded_check['height'] > 0, "Expanded subgroup height must be > 0"
            
            # Sublink hover and appearance
            sublink = links_box.locator(".nav-sub-link").first
            if sublink.count() > 0:
                sublink_info = sublink.evaluate("""(el) => {
                    const cs = window.getComputedStyle(el);
                    const lcs = window.getComputedStyle(el.querySelector('.nav-link-label') || el);
                    return {
                        text: el.innerText.trim(),
                        color: lcs.color,
                        bg: cs.backgroundColor
                    };
                }""")
                print(f"   Sublink check ({sublink_info['text']}): color={sublink_info['color']}, bg={sublink_info['bg']}")
                assert sublink_info['color'] in ['rgb(41, 53, 46)', 'rgb(69, 84, 75)', 'rgb(23, 107, 69)'], "Sublink color invalid"

    # 5. Desktop Sidebar Collapse to 0px
    collapse_btn = page.locator("#sidebarCollapseBtn")
    if collapse_btn.count() > 0:
        collapse_btn.click()
        page.wait_for_timeout(300)
        collapse_info = page.evaluate("""() => {
            const sidebar = document.getElementById('sidebar');
            const main = document.querySelector('.main');
            const cs = window.getComputedStyle(sidebar);
            const ms = main ? window.getComputedStyle(main) : null;
            return {
                sidebarWidth: sidebar.offsetWidth,
                sidebarTransform: cs.transform,
                sidebarVisibility: cs.visibility,
                mainMarginLeft: ms ? ms.marginLeft : null,
                mainWidth: ms ? ms.width : null
            };
        }""")
        print(f"7. Desktop Collapsed State:")
        print(f"   Sidebar Width: {collapse_info['sidebarWidth']}px (Expected 0px)")
        print(f"   Sidebar Visibility: {collapse_info['sidebarVisibility']} (Expected hidden)")
        print(f"   Main Margin-Left: {collapse_info['mainMarginLeft']} (Expected 0px)")
        assert collapse_info['sidebarWidth'] == 0, f"Sidebar width not 0px: {collapse_info['sidebarWidth']}"
        assert collapse_info['mainMarginLeft'] == '0px', f"Main margin not 0px: {collapse_info['mainMarginLeft']}"
        
        # Expand back
        # In desktop collapsed, expand can be triggered by calling window.setSidebarCollapsed(false) or hamburger
        page.evaluate("() => { if (window.setSidebarCollapsed) window.setSidebarCollapsed(false); }")
        page.wait_for_timeout(300)
        expanded_info = page.evaluate("""() => {
            const sidebar = document.getElementById('sidebar');
            return { width: sidebar.offsetWidth };
        }""")
        print(f"   Restored Sidebar Width: {expanded_info['width']}px (Expected 256px)")
        assert expanded_info['width'] == 256, f"Sidebar width not 256px: {expanded_info['width']}"

    print(f"✅ {role.upper()} PORTAL SIDEBAR INTERACTION SUITE PASSED PERFECTLY!")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    test_portal(page, "http://127.0.0.1:3000/pages/student/student.html", "student")
    test_portal(page, "http://127.0.0.1:3000/pages/teacher/teacher.html", "teacher")
    test_portal(page, "http://127.0.0.1:3000/pages/principal/principal.html", "principal")
    test_portal(page, "http://127.0.0.1:3000/pages/admin/admin.html", "admin")
    
    browser.close()
