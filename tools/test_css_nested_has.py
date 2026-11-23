from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    
    test_res = page.evaluate("""() => {
        const s = document.createElement('style');
        try {
            s.sheet; // null before insert
        } catch(e){}
        document.head.appendChild(s);
        
        let validNested = false;
        try {
            s.sheet.insertRule('body:has(.hero:has(.hero-body)) { color: red; }', 0);
            validNested = true;
        } catch(e) {
            validNested = false;
        }
        
        let validNonNested = false;
        try {
            s.sheet.insertRule('body:has(.hero-body) { color: red; }', 0);
            validNonNested = true;
        } catch(e) {
            validNonNested = false;
        }
        
        return { validNested, validNonNested };
    }""")
    print("CSS test results:", test_res)
    b.close()
