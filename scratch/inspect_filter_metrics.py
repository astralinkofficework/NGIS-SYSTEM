from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    urls = [
        ("http://127.0.0.1:3000/pages/student/student-exams.html", "Student Exams"),
        ("http://127.0.0.1:3000/pages/student/student-grades.html", "Student Grades"),
        ("http://127.0.0.1:3000/pages/teacher/teacher-attendance.html", "Teacher Attendance"),
        ("http://127.0.0.1:3000/pages/admin/admin-news.html", "Admin News"),
        ("http://127.0.0.1:3000/pages/teacher/teacher-roster.html", "Teacher Roster")
    ]
    
    for url, title in urls:
        print(f"\n==================== {title} ({url}) ====================")
        page.goto(url)
        page.wait_for_timeout(800)
        
        info = page.evaluate("""() => {
            const selects = Array.from(document.querySelectorAll('select, .toolbar-select, input[type="search"], .search-input, [data-dropdown-trigger], .filter-pill-btn, .filter-chip'));
            return selects.map(el => {
                const cs = window.getComputedStyle(el);
                return {
                    tag: el.tagName,
                    id: el.id,
                    className: el.className,
                    height: el.offsetHeight,
                    width: el.offsetWidth,
                    paddingTop: cs.paddingTop,
                    paddingBottom: cs.paddingBottom,
                    paddingLeft: cs.paddingLeft,
                    paddingRight: cs.paddingRight,
                    fontSize: cs.fontSize,
                    fontWeight: cs.fontWeight,
                    border: cs.border,
                    borderRadius: cs.borderRadius,
                    bg: cs.backgroundColor,
                    color: cs.color,
                    val: el.tagName === 'SELECT' && el.options.length ? el.options[el.selectedIndex]?.text : el.placeholder || el.innerText?.trim()
                };
            });
        }""")
        
        for item in info[:6]:
            print(f"[{item['tag']}] #{item['id']} ({item['val']}):")
            print(f"   Height: {item['height']}px | BorderRadius: {item['borderRadius']} | Font: {item['fontSize']} ({item['fontWeight']})")
            print(f"   Padding: {item['paddingTop']} {item['paddingRight']} {item['paddingBottom']} {item['paddingLeft']} | Border: {item['border']}")
            print(f"   BG: {item['bg']} | Color: {item['color']}")
            
    browser.close()
