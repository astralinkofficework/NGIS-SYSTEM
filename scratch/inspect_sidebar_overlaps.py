from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    for url, role in [("http://127.0.0.1:3000/pages/admin/admin.html", "admin"),
                      ("http://127.0.0.1:3000/pages/principal/principal.html", "principal"),
                      ("http://127.0.0.1:3000/pages/teacher/teacher.html", "teacher"),
                      ("http://127.0.0.1:3000/pages/student/student.html", "student")]:
        page.goto(url)
        page.wait_for_timeout(1000)
        
        info = page.evaluate("""() => {
            const sidebar = document.getElementById('sidebar');
            if (!sidebar) return { error: 'No sidebar' };
            const sRect = sidebar.getBoundingClientRect();
            const links = Array.from(sidebar.querySelectorAll('.nav-link, .nav-group-label, .nav-subgroup-label'));
            
            const overlaps = [];
            for (let i = 0; i < links.length; i++) {
                const r1 = links[i].getBoundingClientRect();
                if (r1.width === 0 || r1.height === 0) continue;
                for (let j = i + 1; j < links.length; j++) {
                    const r2 = links[j].getBoundingClientRect();
                    if (r2.width === 0 || r2.height === 0) continue;
                    // check vertical overlap
                    const vOverlap = Math.max(0, Math.min(r1.bottom, r2.bottom) - Math.max(r1.top, r2.top));
                    if (vOverlap > 2) {
                        overlaps.push({
                            item1: links[i].innerText.trim() || links[i].className,
                            item2: links[j].innerText.trim() || links[j].className,
                            vOverlap: vOverlap,
                            r1: { top: r1.top, bottom: r1.bottom, height: r1.height },
                            r2: { top: r2.top, bottom: r2.bottom, height: r2.height }
                        });
                    }
                }
            }
            
            // Also check overflow of side-nav
            const sideNav = sidebar.querySelector('.side-nav');
            const snStyle = sideNav ? window.getComputedStyle(sideNav) : null;
            
            return {
                sidebarWidth: sRect.width,
                totalLinks: links.length,
                overlapsCount: overlaps.length,
                sampleOverlaps: overlaps.slice(0, 5),
                sideNavOverflowY: snStyle ? snStyle.overflowY : null,
                sideNavScrollHeight: sideNav ? sideNav.scrollHeight : null,
                sideNavClientHeight: sideNav ? sideNav.clientHeight : null
            };
        }""")
        print(f"\n==================== {role.upper()} SIDEBAR GEOMETRY ====================")
        print(f"Width: {info.get('sidebarWidth')}, Total links: {info.get('totalLinks')}, Overlaps: {info.get('overlapsCount')}")
        if info.get('sampleOverlaps'):
            print("Sample overlaps:")
            for ov in info['sampleOverlaps']:
                print(" ", ov)
                
    browser.close()
