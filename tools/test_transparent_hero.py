from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={'width': 1280, 'height': 800})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    
    # Inject test styles
    page.evaluate("""() => {
        const style = document.createElement('style');
        style.innerHTML = `
            /* Test transparent topbar over hero */
            .ngis-navbar {
                border-bottom: none !important;
                background: transparent !important;
                background-color: transparent !important;
                box-shadow: none !important;
            }
            .main > .hero.hero-main,
            .main > #heroBanner:has(.hero-body),
            .main > .hero:has(.hero-body) {
                margin-top: -72px !important;
                padding-top: 80px !important;
            }
            /* White text and icons when on green hero */
            body:has(.hero:has(.hero-body)) .ngis-nav-brand-title,
            body:has(.hero.hero-main) .ngis-nav-brand-title,
            body:has(.hero:has(.hero-body)) .ngis-nav-brand-sub,
            body:has(.hero.hero-main) .ngis-nav-brand-sub {
                color: #FFFFFF !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-btn,
            body:has(.hero.hero-main) .ngis-nav-btn {
                color: #FFFFFF !important;
                background: transparent !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-profile-name,
            body:has(.hero.hero-main) .ngis-profile-name {
                color: #FFFFFF !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-profile-role,
            body:has(.hero.hero-main) .ngis-profile-role {
                color: rgba(255, 255, 255, 0.8) !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-profile-caret,
            body:has(.hero.hero-main) .ngis-profile-caret {
                color: #FFFFFF !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-profile-chip,
            body:has(.hero.hero-main) .ngis-nav-profile-chip {
                background: transparent !important;
                border: none !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-search-wrap,
            body:has(.hero.hero-main) .ngis-nav-search-wrap {
                background: rgba(255, 255, 255, 0.15) !important;
                border-color: rgba(255, 255, 255, 0.3) !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-search-input,
            body:has(.hero.hero-main) .ngis-nav-search-input {
                color: #FFFFFF !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-search-input::placeholder,
            body:has(.hero.hero-main) .ngis-nav-search-input::placeholder {
                color: rgba(255, 255, 255, 0.8) !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-search-icon,
            body:has(.hero.hero-main) .ngis-nav-search-icon {
                color: rgba(255, 255, 255, 0.85) !important;
            }
            body:has(.hero:has(.hero-body)) .ngis-nav-search-kbd,
            body:has(.hero.hero-main) .ngis-nav-search-kbd {
                background: rgba(255, 255, 255, 0.2) !important;
                border-color: rgba(255, 255, 255, 0.35) !important;
                color: #FFFFFF !important;
            }
        `;
        document.head.appendChild(style);
    }""")
    
    page.screenshot(path='test_transparent_topbar_over_hero.png')
    print("Screenshot saved to test_transparent_topbar_over_hero.png")
    b.close()
