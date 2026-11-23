from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(1200)
    
    # Check elements and take screenshot
    data = page.evaluate("""() => {
        const nb = document.querySelector('.ngis-navbar');
        const hero = document.querySelector('#heroBanner, .hero');
        const lead = document.querySelector('#annHeroWrap article');
        const cards = document.querySelectorAll('#annMagGrid article');
        const notices = document.querySelectorAll('#annNoticesBd > div');
        const mostRead = document.querySelectorAll('#annMostReadBd > div');
        const agenda = document.querySelectorAll('#annEventsBd > div');
        const ticker = document.querySelector('#annTickerTrack');
        const heroTitle = document.querySelector('.hero-title');
        
        return {
            nb_bg: nb ? getComputedStyle(nb).backgroundColor : null,
            hero_bg: hero ? getComputedStyle(hero).backgroundColor : null,
            heroTitle_color: heroTitle ? getComputedStyle(heroTitle).color : null,
            lead_title: lead ? lead.querySelector('h1').textContent.trim() : null,
            card_count: cards.length,
            notices_count: notices.length,
            mostRead_count: mostRead.length,
            agenda_count: agenda.length,
            ticker_text: ticker ? ticker.textContent.slice(0, 100) : null
        };
    }""")
    print("Page Evaluation Data:")
    for k, v in data.items():
        print(f"  {k}: {v}")
        
    page.screenshot(path='tools/new_announcements_1440.png', full_page=False)
    print("Saved screenshot to tools/new_announcements_1440.png")
    browser.close()
