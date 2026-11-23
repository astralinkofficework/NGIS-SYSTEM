import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={'width': 1440, 'height': 900})
        page = await context.new_page()

        print("Navigating to student.html...")
        await page.goto('http://127.0.0.1:3000/pages/student/student.html', wait_until='networkidle')
        await page.wait_for_timeout(1000)

        # 1. Verify tablist structure
        tablist = await page.query_selector('.workspace-tasks-tabs[role="tablist"]')
        assert tablist is not None, "Tablist with role='tablist' not found!"

        tabs = await page.query_selector_all('.workspace-task-tab')
        assert len(tabs) == 3, f"Expected 3 tabs, found {len(tabs)}"

        # 2. Check Upcoming (default active)
        active_tab = await page.query_selector('.workspace-task-tab.active')
        assert active_tab is not None, "No active tab found!"
        active_text = (await active_tab.inner_text()).strip()
        print(f"Default active tab: '{active_text}'")
        assert 'Upcoming' in active_text, f"Expected 'Upcoming' active, got '{active_text}'"

        aria_selected = await active_tab.get_attribute('aria-selected')
        tabindex = await active_tab.get_attribute('tabindex')
        assert aria_selected == 'true', f"Expected aria-selected='true', got {aria_selected}"
        assert tabindex == '0', f"Expected tabindex='0', got {tabindex}"

        # Check background and border styling of active tab
        styles = await page.evaluate('''() => {
            const tab = document.querySelector('.workspace-task-tab.active');
            const comp = window.getComputedStyle(tab);
            return {
                bg: comp.backgroundColor,
                borderBottomWidth: comp.borderBottomWidth,
                borderBottomColor: comp.borderBottomColor,
                borderBottomStyle: comp.borderBottomStyle,
                boxShadow: comp.boxShadow,
                color: comp.color,
                borderRadius: comp.borderRadius
            };
        }''')
        print(f"Active tab computed styles: {styles}")
        # Background should be transparent / rgba(0, 0, 0, 0)
        assert styles['bg'] in ['rgba(0, 0, 0, 0)', 'transparent'], f"Active tab background is not transparent: {styles['bg']}"
        # Box-shadow should be none
        assert styles['boxShadow'] == 'none', f"Active tab has box-shadow: {styles['boxShadow']}"
        # Border bottom should be 2px solid green
        assert styles['borderBottomWidth'] == '2px', f"Border bottom width is {styles['borderBottomWidth']}, expected 2px"
        assert styles['borderBottomColor'] == 'rgb(23, 107, 69)', f"Border bottom color is {styles['borderBottomColor']}, expected rgb(23, 107, 69)"

        # Capture card header screenshot
        tasks_card = await page.query_selector('.workspace-tasks-card')
        await tasks_card.screenshot(path='student_tasks_tabs_upcoming.png')
        print("Captured student_tasks_tabs_upcoming.png")

        # 3. Test Keyboard Navigation (ArrowRight, ArrowLeft, Home, End)
        await active_tab.focus()
        await page.keyboard.press('ArrowRight')
        await page.wait_for_timeout(300)
        past_active = await page.evaluate('''() => {
            const tab = document.querySelector('.workspace-task-tab.active');
            return tab ? tab.getAttribute('data-task-tab') : null;
        }''')
        print(f"After ArrowRight, active tab: '{past_active}'")
        assert past_active == 'past', f"Expected 'past' tab active after ArrowRight, got {past_active}"

        await page.keyboard.press('ArrowRight')
        await page.wait_for_timeout(300)
        overdue_active = await page.evaluate('''() => {
            const tab = document.querySelector('.workspace-task-tab.active');
            return tab ? tab.getAttribute('data-task-tab') : null;
        }''')
        print(f"After second ArrowRight, active tab: '{overdue_active}'")
        assert overdue_active == 'overdue', f"Expected 'overdue' tab active after ArrowRight, got {overdue_active}"

        # Capture overdue view
        await tasks_card.screenshot(path='student_tasks_tabs_overdue.png')
        print("Captured student_tasks_tabs_overdue.png")

        # Verify 15 overdue items rendered
        overdue_count = await page.evaluate('''() => {
            return document.querySelectorAll('.workspace-task-card-row').length;
        }''')
        print(f"Rendered overdue items count: {overdue_count}")
        assert overdue_count == 15, f"Expected 15 overdue items, got {overdue_count}"

        # Check overdue active border styling (while overdue is active)
        overdue_styles = await page.evaluate('''() => {
            const tab = document.querySelector('.workspace-task-tab[data-task-tab="overdue"]');
            const comp = window.getComputedStyle(tab);
            return {
                bg: comp.backgroundColor,
                borderBottomWidth: comp.borderBottomWidth,
                borderBottomColor: comp.borderBottomColor,
                color: comp.color
            };
        }''')
        print(f"Overdue active styles: {overdue_styles}")
        assert overdue_styles['borderBottomWidth'] == '2px', f"Expected 2px borderBottomWidth, got {overdue_styles['borderBottomWidth']}"
        assert overdue_styles['borderBottomColor'] == 'rgb(23, 107, 69)', f"Overdue border bottom is {overdue_styles['borderBottomColor']}"

        # Test Home key
        await page.keyboard.press('Home')
        await page.wait_for_timeout(300)
        home_active = await page.evaluate('''() => {
            const tab = document.querySelector('.workspace-task-tab.active');
            return tab ? tab.getAttribute('data-task-tab') : null;
        }''')
        print(f"After Home key, active tab: '{home_active}'")
        assert home_active == 'upcoming', f"Expected 'upcoming' after Home key, got {home_active}"

        # Test End key
        await page.keyboard.press('End')
        await page.wait_for_timeout(300)
        end_active = await page.evaluate('''() => {
            const tab = document.querySelector('.workspace-task-tab.active');
            return tab ? tab.getAttribute('data-task-tab') : null;
        }''')
        print(f"After End key, active tab: '{end_active}'")
        assert end_active == 'overdue', f"Expected 'overdue' after End key, got {end_active}"

        # 4. Click 'Past' tab
        past_tab = await page.query_selector('[data-task-tab="past"]')
        await past_tab.click()
        await page.wait_for_timeout(300)
        await tasks_card.screenshot(path='student_tasks_tabs_past.png')
        print("Captured student_tasks_tabs_past.png")

        # 5. Test Submission and dynamic overdue count decrement
        # Switch to overdue tab
        overdue_tab = await page.query_selector('[data-task-tab="overdue"]')
        await overdue_tab.click()
        await page.wait_for_timeout(300)
        initial_tab_text = (await overdue_tab.inner_text()).strip()
        print(f"Initial Overdue tab text: '{initial_tab_text}'")
        assert 'Overdue (15)' in initial_tab_text, f"Expected 'Overdue (15)', got {initial_tab_text}"

        # Trigger submission of overdue-1
        await page.evaluate('''() => {
            window.handleAssignmentSubmit('overdue-1');
        }''')
        await page.wait_for_timeout(400)

        updated_tab_text = (await overdue_tab.inner_text()).strip()
        print(f"Updated Overdue tab text after submit: '{updated_tab_text}'")
        assert 'Overdue (14)' in updated_tab_text, f"Expected 'Overdue (14)', got {updated_tab_text}"

        # 6. Test Responsive Viewports
        viewports = [
            (320, 568, '320px'),
            (375, 667, '375px'),
            (390, 844, '390px'),
            (430, 932, '430px'),
            (768, 1024, '768px'),
            (1024, 768, '1024px'),
            (1440, 900, '1440px'),
            (1920, 1080, '1920px')
        ]

        for w, h, label in viewports:
            await page.set_viewport_size({'width': w, 'height': h})
            await page.wait_for_timeout(300)
            
            # Check for horizontal overflow
            overflow = await page.evaluate('''() => {
                const tabs = document.querySelector('.workspace-tasks-tabs');
                const head = document.querySelector('.workspace-tasks-head');
                return {
                    tabsScrollWidth: tabs.scrollWidth,
                    tabsClientWidth: tabs.clientWidth,
                    headScrollWidth: head.scrollWidth,
                    headClientWidth: head.clientWidth,
                    hasTabsOverflow: tabs.scrollWidth > tabs.clientWidth + 1,
                    hasHeadOverflow: head.scrollWidth > head.clientWidth + 1
                };
            }''')
            print(f"Viewport {label}: tabs overflow = {overflow['hasTabsOverflow']}, head overflow = {overflow['hasHeadOverflow']}")
            assert not overflow['hasTabsOverflow'], f"Tabs overflow at {label}!"
            assert not overflow['hasHeadOverflow'], f"Header overflow at {label}!"

            if label == '390px':
                await tasks_card.screenshot(path='student_tasks_tabs_mobile.png')
                print("Captured student_tasks_tabs_mobile.png")

        # 7. Check Focus Indicator screenshot
        await page.set_viewport_size({'width': 1440, 'height': 900})
        upcoming_tab = await page.query_selector('[data-task-tab="upcoming"]')
        await upcoming_tab.click()
        await page.keyboard.press('Tab')
        await tasks_card.screenshot(path='student_tasks_tabs_focus.png')
        print("Captured student_tasks_tabs_focus.png")

        await browser.close()
        print("All verification steps passed with 100% success!")

if __name__ == '__main__':
    asyncio.run(main())
