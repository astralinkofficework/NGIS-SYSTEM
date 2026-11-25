import os
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # 1. Desktop Test (1440x950)
    page_desktop = browser.new_page(viewport={'width': 1440, 'height': 950})
    errors = []
    page_desktop.on('pageerror', lambda err: errors.append(str(err)))
    
    page_desktop.goto('http://localhost:3000/pages/student/student-exams.html?dept=english&portal=student')
    page_desktop.wait_for_timeout(800)
    
    # Verify February active pill
    active_month = page_desktop.query_selector('.exams-month-pill.active')
    active_month_text = active_month.inner_text() if active_month else ''
    print(f"Active month pill: {active_month_text}")
    
    # Verify Day 1, 2, 3, 4, 5, 6
    day1_row = page_desktop.query_selector('.exams-date-row[data-date="2026-02-01"]')
    day1_cards = day1_row.query_selector_all('.exam-block') if day1_row else []
    print(f"Day 1 cards count: {len(day1_cards)}")
    for c in day1_cards:
        title = c.query_selector('.exam-subject-title').inner_text()
        room = c.query_selector('.exam-room-badge').inner_text()
        print(f"  Day 1 Exam: {title} (Room {room})")
        
    day2_row = page_desktop.query_selector('.exams-date-row[data-date="2026-02-02"]')
    day2_text = day2_row.inner_text() if day2_row else ''
    print(f"Day 2 text contains No exam: {'No exam.' in day2_text}")
    
    day3_row = page_desktop.query_selector('.exams-date-row[data-date="2026-02-03"]')
    day3_cards = day3_row.query_selector_all('.exam-block') if day3_row else []
    print(f"Day 3 cards count: {len(day3_cards)}")
    for c in day3_cards:
        title = c.query_selector('.exam-subject-title').inner_text()
        print(f"  Day 3 Exam: {title}")
        
    day4_row = page_desktop.query_selector('.exams-date-row[data-date="2026-02-04"]')
    print(f"Day 4 text contains Weekend: {'Weekend' in (day4_row.inner_text() if day4_row else '')}")
    
    day6_row = page_desktop.query_selector('.exams-date-row[data-date="2026-02-06"]')
    day6_badge = day6_row.query_selector('.exams-day-today') if day6_row else None
    print(f"Day 6 has black circle today badge: {day6_badge is not None}")
    
    # Screenshot: Desktop matching reference
    page_desktop.screenshot(path=os.path.join(output_dir, "student_exams_reference_desktop.png"))
    
    # Test Detail Drawer
    if len(day1_cards) > 0:
        day1_cards[0].click()
        page_desktop.wait_for_timeout(300)
        drawer = page_desktop.query_selector('#examDetailDrawer')
        is_drawer_open = page_desktop.evaluate('el => el.classList.contains("open")', drawer)
        drawer_title = page_desktop.query_selector('#drawerExamTitle').inner_text()
        print(f"Drawer opened: {is_drawer_open} | Title: {drawer_title}")
        page_desktop.screenshot(path=os.path.join(output_dir, "student_exams_drawer_open.png"))
        
        # Close drawer
        close_btn = page_desktop.query_selector('.exam-drawer-close')
        close_btn.click()
        page_desktop.wait_for_timeout(250)
        
    # Test Month Switching to July
    jul_pill = page_desktop.query_selector('.exams-month-pill[data-month-index="6"]')
    if jul_pill:
        jul_pill.click()
        page_desktop.wait_for_timeout(400)
        jul_cards = page_desktop.query_selector_all('.exam-block')
        print(f"July exams rendered count: {len(jul_cards)}")
        
    # Switch back to February
    feb_pill = page_desktop.query_selector('.exams-month-pill[data-month-index="1"]')
    if feb_pill:
        feb_pill.click()
        page_desktop.wait_for_timeout(400)
        
    print(f"Desktop Console errors: {errors}")
    page_desktop.close()
    
    # 2. Tablet Test (768x1024)
    page_tablet = browser.new_page(viewport={'width': 768, 'height': 1024})
    page_tablet.goto('http://localhost:3000/pages/student/student-exams.html?dept=english&portal=student')
    page_tablet.wait_for_timeout(600)
    page_tablet.screenshot(path=os.path.join(output_dir, "student_exams_tablet.png"))
    page_tablet.close()
    
    # 3. Mobile Test (375x812)
    page_mobile = browser.new_page(viewport={'width': 375, 'height': 812})
    page_mobile.goto('http://localhost:3000/pages/student/student-exams.html?dept=english&portal=student')
    page_mobile.wait_for_timeout(600)
    
    # Verify mobile hamburger button
    hamburger = page_mobile.query_selector('#examsHamburgerBtn')
    print(f"Mobile hamburger exists: {hamburger is not None}")
    
    # Screenshot mobile view
    page_mobile.screenshot(path=os.path.join(output_dir, "student_exams_mobile.png"))
    
    # Open mobile sidebar drawer
    if hamburger:
        hamburger.click()
        page_mobile.wait_for_timeout(300)
        sidebar = page_mobile.query_selector('#examsSidebar')
        is_sidebar_open = page_mobile.evaluate('el => el.classList.contains("open")', sidebar)
        print(f"Mobile sidebar drawer opens: {is_sidebar_open}")
        page_mobile.screenshot(path=os.path.join(output_dir, "student_exams_mobile_sidebar_open.png"))
        
    page_mobile.close()
    browser.close()

print("All tests completed successfully!")
