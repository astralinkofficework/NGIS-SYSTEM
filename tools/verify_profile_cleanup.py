import os
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 800})
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))

    page.goto('http://localhost:3000/pages/student/student-profile.html')
    page.wait_for_timeout(1000)

    # Verify elements are removed
    achievements = page.query_selector('.pf2-achievements')
    advisor = page.query_selector('.pf2-advisor')
    tab_academic = page.query_selector('#pf2TabAcademic')
    pane_academic = page.query_selector('#pf2PaneAcademic')

    print(f"Achievements removed: {achievements is None}")
    print(f"Advisor removed: {advisor is None}")
    print(f"Academic tab removed: {tab_academic is None}")
    print(f"Academic pane removed: {pane_academic is None}")

    # Take screenshot of Personal Information tab
    page.screenshot(path=os.path.join(output_dir, "profile_personal_tab.png"))

    # Click Activity Logs tab
    act_tab = page.query_selector('#pf2TabActivity')
    if act_tab:
        act_tab.click()
        page.wait_for_timeout(500)
        pane_act = page.query_selector('#pf2PaneActivity')
        pane_pers = page.query_selector('#pf2PanePersonal')
        act_hidden = pane_act.get_attribute('hidden') is not None
        pers_hidden = pane_pers.get_attribute('hidden') is not None
        print(f"Activity pane hidden: {act_hidden}")
        print(f"Personal pane hidden: {pers_hidden}")
        page.screenshot(path=os.path.join(output_dir, "profile_activity_tab.png"))

    print(f"Page errors: {errors}")
    browser.close()

print("Verification finished successfully!")
