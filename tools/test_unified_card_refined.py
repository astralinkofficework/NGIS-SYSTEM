from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(300)

    # Restructure DOM via page.evaluate
    page.evaluate('''() => {
        const headerStrip = document.querySelector('.pf2-header-strip');
        const status = document.querySelector('.pf2-status');
        const tabs = document.querySelector('.pf2-tabs');
        const right = document.querySelector('.pf2-right');
        const panes = document.querySelectorAll('.pf2-pane');

        if (headerStrip) headerStrip.remove();

        // Create main card wrapper in right
        const mainCard = document.createElement('div');
        mainCard.className = 'pf2-card pf2-main-card';

        // Head with tabs on left and status on right
        const head = document.createElement('div');
        head.className = 'pf2-main-head';
        head.appendChild(tabs);
        
        // Refined status badge
        const statusPill = document.createElement('div');
        statusPill.className = 'pf2-status-pill';
        statusPill.innerHTML = '<span class=\"pf2-status-dot\"></span><span>Active Student</span><span class=\"pf2-status-sep\">·</span><span>2025–26</span>';
        head.appendChild(statusPill);

        mainCard.appendChild(head);

        // Body with panes
        const body = document.createElement('div');
        body.className = 'pf2-main-body';
        panes.forEach(pane => {
            pane.querySelectorAll('.pf2-card').forEach(c => {
                c.classList.remove('pf2-card');
                c.style.border = 'none';
                c.style.boxShadow = 'none';
                c.style.padding = '0';
                c.style.borderRadius = '0';
            });
            body.appendChild(pane);
        });
        mainCard.appendChild(body);

        right.innerHTML = '';
        right.appendChild(mainCard);
    }''')

    css = """
    .profile-v2-page #heroBanner .hero,
    .profile-v2-page .hero.hero-main {
        background: linear-gradient(115deg, #0F5132 0%, #176B45 55%, #1B7A50 100%) !important;
        border-bottom: none !important;
        padding-bottom: 56px !important;
    }
    .profile-v2-page .subpage-container.pf2-page {
        margin-top: -68px !important;
        padding-top: 0 !important;
        position: relative !important;
        z-index: 20 !important;
    }
    .pf2-overlap { margin-top: 0 !important; }
    .pf2-grid {
        display: grid !important;
        grid-template-columns: 310px minmax(0, 1fr) !important;
        gap: 20px !important;
        align-items: start !important;
    }
    .pf2-main-card {
        background: var(--surface, #fff);
        border: 1px solid var(--border);
        border-radius: var(--pf2-r, 18px);
        box-shadow: 0 1px 3px rgba(16,24,18,.05), 0 10px 24px -14px rgba(16,24,18,.12);
        overflow: hidden;
    }
    .pf2-main-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        padding: 12px 18px;
        border-bottom: 1px solid var(--border);
        background: #fafbfb;
    }
    .pf2-tabs {
        display: flex;
        gap: 4px;
        padding: 4px;
        background: var(--surface-2, #F1F3F2);
        border: 1px solid var(--border);
        border-radius: 12px;
    }
    .pf2-tab {
        min-width: 130px;
        font-size: 12px;
        padding: 8px 14px;
        display: inline-flex;
        align-items: center;
        gap: 7px;
        border-radius: 9px;
        border: none;
        background: transparent;
        color: var(--muted);
        cursor: pointer;
    }
    .pf2-tab.active {
        background: #ffffff;
        color: var(--pf2-green, #176B45);
        box-shadow: 0 1px 3px rgba(16,24,18,.08);
    }
    .pf2-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 12px;
        border-radius: 9999px;
        background: #ffffff;
        border: 1px solid var(--border);
        font-size: 11.5px;
        color: var(--text);
        white-space: nowrap;
        flex-shrink: 0;
    }
    .pf2-status-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--pf2-green, #176B45);
    }
    .pf2-status-sep {
        color: var(--faint, #A0AEC0);
    }
    .pf2-main-body {
        padding: 22px 24px 24px;
    }
    """
    page.add_style_tag(content=css)
    page.wait_for_timeout(300)
    page.screenshot(path='test_unified_refined.png')

    # Measure exact overlap and top alignment
    hero = page.locator('header.hero, .hero').first.bounding_box()
    left_card = page.locator('.pf2-card.pf2-identity').bounding_box()
    right_card = page.locator('.pf2-main-card').bounding_box()

    print('Hero bottom:', hero['y'] + hero['height'])
    print('Left card top:', left_card['y'])
    print('Right card top:', right_card['y'])
    print('Overlap amount:', (hero['y'] + hero['height']) - left_card['y'])
    print('Top alignment diff:', abs(left_card['y'] - right_card['y']))

    browser.close()
    print('Refined test complete')
