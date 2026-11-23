from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    # Go to announcements
    page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(1000)
    
    hero_info = page.evaluate("""() => {
        const hero = document.querySelector('#heroBanner, .hero');
        const nb = document.querySelector('.ngis-navbar');
        if (!hero) return null;
        const cs = window.getComputedStyle(hero);
        const nbCs = nb ? window.getComputedStyle(nb) : null;
        return {
            hero_tag: hero.tagName,
            hero_class: hero.className,
            hero_bg: cs.backgroundColor,
            hero_bg_image: cs.backgroundImage,
            hero_color: cs.color,
            hero_height: hero.offsetHeight,
            hero_rect: hero.getBoundingClientRect(),
            nb_class: nb ? nb.className : null,
            nb_bg: nbCs ? nbCs.backgroundColor : null,
            nb_color: nbCs ? nbCs.color : null,
            body_class: document.body.className,
            body_data_page: document.body.getAttribute('data-page'),
            body_data_portal: document.body.getAttribute('data-portal'),
            body_data_role: document.body.getAttribute('data-role')
        };
    }""")
    print("Announcements Hero Info:", hero_info)
    browser.close()
