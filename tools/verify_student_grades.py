from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 1000})
    
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    
    page.goto('http://127.0.0.1:3000/pages/student/student-grades.html')
    page.wait_for_timeout(800)
    
    cards = page.query_selector_all('.record-row-card')
    card_texts = []
    for c in cards:
        title = c.query_selector('.font-khmer')
        sub = c.query_selector('.text-xs.text-slate-500')
        card_texts.append({
            'khmer': title.inner_text() if title else '',
            'subtitle': sub.inner_text() if sub else ''
        })
    print('Remaining Cards count:', len(cards))
    for i, ct in enumerate(card_texts):
        print(f"  Card {i+1}: {ct['khmer']} - {ct['subtitle']}")
        
    notify_btn = page.query_selector('#btnNotifySem2')
    print('Notify When Ready button exists:', notify_btn is not None)
    
    page.screenshot(path=r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_grades_ready_only.png', full_page=True)
    
    view_btn = cards[0].query_selector('button:has-text("View Card")')
    if view_btn:
        view_btn.click()
        page.wait_for_timeout(300)
        modal = page.query_selector('#reportCardModal')
        is_visible = page.evaluate('el => !el.classList.contains("hidden")', modal)
        print('Report Card modal opens:', is_visible)
        page.screenshot(path=r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_grades_modal_open.png')
        close_btn = modal.query_selector('button[aria-label="Close modal"]')
        if close_btn:
            close_btn.click()
            page.wait_for_timeout(200)
            
    print('Console errors:', errors)
    browser.close()
