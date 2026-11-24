from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(500)

    # Option A: Header strip with status and tabs
    css_a = """
    .profile-v2-page #heroBanner .hero,
    .profile-v2-page .hero.hero-main {
        background: linear-gradient(115deg, #0F5132 0%, #176B45 55%, #1B7A50 100%) !important;
        border-bottom: none;
        padding-bottom: 72px !important;
    }
    .profile-v2-page .subpage-container.pf2-page {
        margin-top: -64px !important;
        padding-top: 0 !important;
        position: relative !important;
        z-index: 20 !important;
    }
    .pf2-overlap { margin-top: 0 !important; }
    .pf2-header-strip {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        margin-bottom: 16px !important;
    }
    .pf2-status {
        margin: 0 !important;
        background: rgba(255, 255, 255, 0.95) !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08) !important;
    }
    .pf2-tabs {
        background: rgba(255, 255, 255, 0.95) !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08) !important;
    }
    """
    page.add_style_tag(content=css_a)
    page.wait_for_timeout(300)
    page.screenshot(path='test_layout_a.png')

    # Reload for Option B
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(300)

    # Option B: Direct card overlap
    # We move pf2-tabs into pf2-right at the top of the right column
    page.evaluate('''() => {
        const tabs = document.querySelector('.pf2-tabs');
        const right = document.querySelector('.pf2-right');
        const headerStrip = document.querySelector('.pf2-header-strip');
        if (headerStrip) headerStrip.style.display = 'none';
        if (tabs && right) {
            right.insertBefore(tabs, right.firstChild);
            tabs.style.display = 'flex';
            tabs.style.background = '#ffffff';
            tabs.style.border = '1px solid #E1E9E3';
            tabs.style.borderRadius = '14px';
            tabs.style.boxShadow = '0 1px 3px rgba(16,24,18,.05), 0 10px 24px -14px rgba(16,24,18,.12)';
        }
    }''')
    css_b = """
    .profile-v2-page #heroBanner .hero,
    .profile-v2-page .hero.hero-main {
        background: linear-gradient(115deg, #0F5132 0%, #176B45 55%, #1B7A50 100%) !important;
        border-bottom: none;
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
        grid-template-columns: minmax(280px, 320px) minmax(0, 1fr) !important;
        gap: 20px !important;
        align-items: start !important;
    }
    """
    page.add_style_tag(content=css_b)
    page.wait_for_timeout(300)
    page.screenshot(path='test_layout_b.png')

    # Option C: Integrated Card Tabs
    # In Option C, pf2-tabs is placed inside the header of the main card, or flush on top of it
    # making the Left Card (pf2-identity) and Right Card (pf2-form-card) tops 100% aligned!
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.wait_for_timeout(300)
    page.evaluate('''() => {
        const tabs = document.querySelector('.pf2-tabs');
        const firstFormCard = document.querySelector('.pf2-form-card');
        const headerStrip = document.querySelector('.pf2-header-strip');
        if (headerStrip) headerStrip.style.display = 'none';
        if (tabs && firstFormCard) {
            // insert tabs right before pf2-form-head
            firstFormCard.insertBefore(tabs, firstFormCard.firstChild);
            tabs.style.display = 'flex';
            tabs.style.background = '#F7F9F7';
            tabs.style.border = '1px solid #E1E9E3';
            tabs.style.borderRadius = '12px';
            tabs.style.marginBottom = '20px';
        }
    }''')
    css_c = """
    .profile-v2-page #heroBanner .hero,
    .profile-v2-page .hero.hero-main {
        background: linear-gradient(115deg, #0F5132 0%, #176B45 55%, #1B7A50 100%) !important;
        border-bottom: none;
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
        grid-template-columns: minmax(280px, 320px) minmax(0, 1fr) !important;
        gap: 20px !important;
        align-items: start !important;
    }
    """
    page.add_style_tag(content=css_c)
    page.wait_for_timeout(300)
    page.screenshot(path='test_layout_c.png')

    browser.close()
    print('Options generated')
