from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(300)
    
    info = page.evaluate("""() => {
        const c = document.querySelector('.dept-card');
        return {
            matchesDept: c.matches('.dept-card'),
            isMotionLoaded: !!window.NGIS_MOTION,
            hasGsap: !!window.gsap
        };
    }""")
    print('Info:', info)
    
    # Check what sets the transform
    page.evaluate("""() => {
        const c = document.querySelector('.dept-card');
        const origSetAttr = c.setAttribute.bind(c);
        c.setAttribute = function(name, val) {
            if (name === 'style' && val.includes('transform')) {
                console.log('SET_ATTR_STYLE:', val, new Error().stack);
            }
            return origSetAttr(name, val);
        };
        const origStyle = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'style').set;
        // Watch style.transform
    }""")
    
    card = page.locator('.dept-card').first
    card.hover()
    page.wait_for_timeout(200)
    
    hover_style = page.evaluate("""() => {
        const c = document.querySelector('.dept-card');
        return {
            inlineTransform: c.style.transform,
            computedTransform: window.getComputedStyle(c).transform
        };
    }""")
    print('Hover style:', hover_style)
    browser.close()
