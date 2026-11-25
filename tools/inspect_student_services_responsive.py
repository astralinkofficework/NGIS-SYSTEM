import os
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    browser = p.chromium.launch()

    viewports = [
        ("mobile_375", 375, 812),
        ("mobile_414", 414, 896),
        ("tablet_768", 768, 1024),
        ("desktop_1024", 1024, 768),
        ("desktop_1280", 1280, 800)
    ]

    for name, w, h in viewports:
        page = browser.new_page(viewport={'width': w, 'height': h})
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))

        page.goto('http://localhost:3000/pages/student/student-services.html')
        page.wait_for_timeout(1000)

        # 1. Horizontal overflow check
        scroll_width = page.evaluate('document.documentElement.scrollWidth')
        client_width = page.evaluate('document.documentElement.clientWidth')
        overflow = scroll_width > client_width
        print(f"[{name}] scrollWidth: {scroll_width}, clientWidth: {client_width}, hasOverflow: {overflow}")

        # 2. FAB visibility check
        fab_display = page.evaluate('''() => {
            const el = document.getElementById('fabNewRequestBtn');
            return el ? window.getComputedStyle(el).display : 'not_found';
        }''')
        print(f"[{name}] fabNewRequestBtn display: {fab_display}")

        # 3. Bottom padding check on tablet/mobile
        pb = page.evaluate('''() => {
            const el = document.querySelector('.sh-unified-view');
            return el ? window.getComputedStyle(el).paddingBottom : null;
        }''')
        print(f"[{name}] .sh-unified-view paddingBottom: {pb}")

        # Screenshot base page
        page.screenshot(path=os.path.join(output_dir, f"services_{name}_fixed.png"))

        # Detailed Mobile checks
        if name == "mobile_375":
            # Check hamburger
            hamb = page.query_selector('[data-action="toggle-sidebar"]')
            print(f"[{name}] Mobile hamburger exists: {hamb is not None}")

            # Check card titles text content
            card_titles = page.evaluate('''() => {
                return Array.from(document.querySelectorAll('.request-item .font-headline-md')).map(el => ({
                    text: el.innerText.trim(),
                    offsetHeight: el.offsetHeight,
                    scrollHeight: el.scrollHeight,
                    offsetWidth: el.offsetWidth
                }));
            }''')
            print(f"[{name}] Card titles: {card_titles}")

            # Test opening Request Details Modal (SR-1005)
            first_card = page.query_selector('.request-item[data-id="SR-1005"]')
            if first_card:
                first_card.click()
                page.wait_for_timeout(500)

                # Check Details modal header visibility
                details_header_info = page.evaluate('''() => {
                    const modal = document.getElementById('requestDetailsModal');
                    const header = modal ? modal.querySelector('header') : null;
                    if (!header) return null;
                    const style = window.getComputedStyle(header);
                    return {
                        display: style.display,
                        visibility: style.visibility,
                        height: style.height,
                        offsetHeight: header.offsetHeight,
                        titleText: header.querySelector('h2') ? header.querySelector('h2').innerText : null
                    };
                }''')
                print(f"[{name}] Request Details Header: {details_header_info}")
                page.screenshot(path=os.path.join(output_dir, f"services_details_modal_{name}_fixed.png"))

                # Test close button
                close_btn = page.query_selector('#requestDetailsModal button[aria-label="Close"]')
                if close_btn:
                    close_btn.click()
                    page.wait_for_timeout(400)

            # Test opening Guided 4-step New Request Modal
            hero_btn = page.query_selector('#openNewRequestHeroBtn')
            if hero_btn:
                hero_btn.click()
                page.wait_for_timeout(500)

                # Check New Request Modal header and body
                wizard_info = page.evaluate('''() => {
                    const modal = document.getElementById('mobileNewRequestModal');
                    if (!modal) return null;
                    const style = window.getComputedStyle(modal);
                    const title = modal.querySelector('#serviceWizardStepTitle');
                    const cancelBtn = modal.querySelector('#srvCancelBtn');
                    return {
                        display: style.display,
                        opacity: style.opacity,
                        backdropFilter: style.backdropFilter,
                        titleText: title ? title.innerText : null,
                        cancelVisible: cancelBtn ? window.getComputedStyle(cancelBtn).display !== 'none' : false
                    };
                }''')
                print(f"[{name}] Wizard Modal Info: {wizard_info}")
                page.screenshot(path=os.path.join(output_dir, f"services_new_request_modal_{name}_fixed.png"))

                # Test Cancel button
                cancel_btn = page.query_selector('#srvCancelBtn')
                if cancel_btn:
                    cancel_btn.click()
                    page.wait_for_timeout(400)
                    is_closed = page.evaluate('''() => {
                        const modal = document.getElementById('mobileNewRequestModal');
                        return modal.classList.contains('hidden') || window.getComputedStyle(modal).display === 'none';
                    }''')
                    print(f"[{name}] Wizard modal closed cleanly after Cancel: {is_closed}")

        if errors:
            print(f"[{name}] Page errors: {errors}")

        page.close()

    browser.close()
print("All responsive inspections complete!")
