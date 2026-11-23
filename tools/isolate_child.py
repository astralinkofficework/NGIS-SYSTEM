from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    # Check each child individually
    res = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const results = [];
        const children = Array.from(nav.children);
        
        // Hide all children first
        children.forEach(c => c.style.display = 'none');
        
        // Now test showing each child
        for (const c of children) {
            c.style.display = '';
            // We'll test in python by showing one at a time
        }
        return children.map(c => c.className);
    }""")
    
    for cls in res:
        # Reload page fresh
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(500)
        # Hide ONLY this one class
        page.evaluate(f"""() => {{
            const el = document.querySelector('.{cls.split()[0]}');
            if (el) el.style.display = 'none';
        }}""")
        shot = f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/hide_{cls.split()[0]}.png"
        page.screenshot(path=shot)
        im = Image.open(shot)
        print(f"When hiding '{cls.split()[0]}': pixel at (100, 60) =", im.getpixel((100, 60)), "at (100, 10) =", im.getpixel((100, 10)))
        
    b.close()
