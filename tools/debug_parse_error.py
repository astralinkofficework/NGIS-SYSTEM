import urllib.request
from playwright.sync_api import sync_playwright

req = urllib.request.urlopen("http://127.0.0.1:3000/assets/css/navbar.css")
content = req.read().decode('utf-8')

# Let's inspect content around 24505
start = max(0, 24505 - 400)
end = min(len(content), 24505 + 400)
print("=== SNIPPET IN NAVBAR.CSS ===")
print(content[start:end])
print("=============================")

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    
    # Try inserting the style into a style element directly to see what Chromium does
    err = page.evaluate("""() => {
        const style = document.createElement('style');
        style.textContent = `
            .ngis-navbar-on-hero .ngis-nav-brand-title { color: #FFFFFF !important; }
        `;
        document.head.appendChild(style);
        const title = document.querySelector('.ngis-nav-brand-title');
        return {
            colorWithInlineStyle: window.getComputedStyle(title).color,
            sheetRulesCount: style.sheet.cssRules.length
        };
    }""")
    print("Test inline style result:", err)
    b.close()
