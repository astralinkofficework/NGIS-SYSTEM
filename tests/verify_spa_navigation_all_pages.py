import glob
import json
import os
import threading
import time
from playwright.sync_api import sync_playwright
import server

OUT_DIR = "C:/Users/oudom/.gemini/antigravity/brain/4001807b-355f-49e2-802c-bb0e9343bb4d/scratch/audit"
os.makedirs(OUT_DIR, exist_ok=True)

PORT = 3098
BASE_URL = f"http://127.0.0.1:{PORT}"

VIEWPORTS_9 = [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920]

PERSONAS = {
    "student": {
        "id": "stu-001",
        "name": "Phou Neta Rin",
        "email": "nrinphouneta@ngis.edu.kh",
        "role": "student",
        "portal": "student",
        "grade": "10A",
    },
    "teacher": {
        "id": "tch-001",
        "name": "Sokha Mean",
        "email": "sokha.mean@ngis.edu.kh",
        "role": "teacher",
        "portal": "teacher",
    },
    "principal": {
        "id": "pri-001",
        "name": "Sovannarith Chan",
        "email": "principal@ngis.edu.kh",
        "role": "principal",
        "portal": "principal",
    },
    "admin": {
        "id": "adm-001",
        "name": "Admin User",
        "email": "admin@ngis.edu.kh",
        "role": "admin",
        "portal": "admin",
    },
}

EXCLUDED = {
    "index.html",
    "pages-directory.html",
    "404.html",
    "access-denied.html",
    "error.html",
    "onboarding.html",
    "transcript-viewer.html",
    "admin-users.html",
    "admin-modal-add-subject.html",
}


def start_server():
    server.app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False, threaded=True)


def discover_pages():
    pages = sorted(p.replace("\\", "/") for p in glob.glob("pages/**/*.html", recursive=True))
    spa_routes = {"student": [], "teacher": [], "principal": [], "admin": []}
    non_spa = []
    for p in pages:
        fname = p.split("/")[-1]
        if fname in EXCLUDED:
            non_spa.append((p, "excluded"))
            continue
        txt = open(p, encoding="utf-8", errors="ignore").read()
        if "layout.js" not in txt or ("<main" not in txt and 'class="main"' not in txt and "class='main'" not in txt):
            non_spa.append((p, "no-layout-or-main"))
            continue
        portal = p.split("/")[1]
        if portal == "shared":
            spa_routes["student"].append(f"/{p}?portal=student")
        elif portal in spa_routes:
            spa_routes[portal].append(f"/{p}")
        else:
            non_spa.append((p, f"unknown-portal:{portal}"))
    return spa_routes, non_spa


def seed_persona(page, role):
    user = json.dumps(PERSONAS[role])
    page.add_init_script(f"""() => {{
        try {{
            localStorage.setItem('ngis_user', {json.dumps(user)});
            localStorage.setItem('auth_user', {json.dumps(user)});
            localStorage.setItem('ngis_lang', 'en');
            localStorage.setItem('ngis-theme', 'light');
        }} catch (e) {{}}
    }}""")


def measure_dom(page):
    return page.evaluate("""() => {
        const vw = window.innerWidth;
        const main = document.querySelector('.shell > .main, .shell > main, main#main, main, .main');
        const mainRect = main ? main.getBoundingClientRect() : null;
        const scrollW = document.documentElement.scrollWidth;
        const overflowX = scrollW - vw;

        // Check hamburger visibility on mobile <= 1024
        const hamburgers = Array.from(document.querySelectorAll('[data-action="toggle-sidebar"], .hamburger-btn, .mobile-hamburger-btn, .htb-hamburger'));
        const visibleHamburger = hamburgers.some(el => {
            const r = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width >= 20 && r.height >= 20;
        });

        // Check chip dock active item
        const chip = document.querySelector('#ngisChipDock .ngis-chip-item.is-active');
        const chipStyle = chip ? getComputedStyle(chip) : null;

        // Check abnormally stretched buttons (single-line label button taller than 110px)
        const stretchedButtons = [];
        document.querySelectorAll('button, a.btn, a.btn-primary, a[class*="rounded"]').forEach(btn => {
            if (btn.closest('#sidebar, #ngisChipDock, .fc')) return;
            const cs = getComputedStyle(btn);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            const r = btn.getBoundingClientRect();
            if (r.width > 0 && r.height > 110 && (btn.innerText || '').trim().length > 0 && (btn.innerText || '').trim().length < 50 && !btn.querySelector('img, canvas, table')) {
                stretchedButtons.push({ text: (btn.innerText || '').trim().slice(0, 40), w: Math.round(r.width), h: Math.round(r.height) });
            }
        });

        // Check Tailwind style presence if cdn.tailwindcss.com is in head/doc
        const twEl = Array.from(document.querySelectorAll('style')).find(s => s.textContent.includes('--tw-border-spacing-x'));

        // Check bold violations >= 700 in computed visible headings/buttons (quick sample)
        return {
            url: location.pathname + location.search,
            spaMarker: window.__spaMarker || null,
            vw,
            overflowX,
            mainHeight: mainRect ? Math.round(mainRect.height) : 0,
            mainWidth: mainRect ? Math.round(mainRect.width) : 0,
            visibleHamburger,
            chipActiveBg: chipStyle ? chipStyle.backgroundColor : null,
            chipAriaSelected: chip ? chip.getAttribute('aria-selected') : null,
            stretchedButtons,
            twLen: twEl ? twEl.textContent.length : 0,
            twDisabled: twEl ? !!twEl.disabled : null,
            heroBodyCount: document.querySelectorAll('.hero-body').length,
            subpageDir: document.querySelector('.subpage-container') ? getComputedStyle(document.querySelector('.subpage-container')).flexDirection : null,
            bodyRole: document.body.getAttribute('data-role') || ''
        };
    }""")


def main():
    t = threading.Thread(target=start_server, daemon=True)
    t.start()
    time.sleep(1.2)

    spa_routes, non_spa = discover_pages()
    total_spa = sum(len(v) for v in spa_routes.values())
    print(f"Discovered {total_spa} SPA-eligible routes + {len(non_spa)} excluded/standalone routes")

    report = {
        "totals": {"spa_routes": total_spa, "non_spa": len(non_spa)},
        "repro_metrics": {},
        "viewport_9_audit": [],
        "portal_spa_audit": [],
        "lifecycle_tests": {},
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            # 1. Portal-by-portal full SPA sweep at mobile (390x844) & desktop (1280x800)
            entry_pages = {
                "student": "/pages/student/student.html",
                "teacher": "/pages/teacher/teacher.html",
                "principal": "/pages/principal/principal.html",
                "admin": "/pages/admin/admin.html",
            }

            for role, routes in spa_routes.items():
                for vw, vh in [(390, 844), (1280, 800)]:
                    ctx = browser.new_context(viewport={"width": vw, "height": vh})
                    page = ctx.new_page()
                    seed_persona(page, role)

                    page_errors = []
                    console_errors = []
                    failed_assets = []
                    page.on("pageerror", lambda err: page_errors.append(f"{page.url}: {err}"))
                    page.on("console", lambda msg: console_errors.append(f"{page.url}: {msg.text}") if msg.type == "error" else None)
                    page.on("response", lambda res: failed_assets.append(f"{res.status} {res.url} (on {page.url})") if res.status >= 400 and res.url.startswith(BASE_URL) else None)

                    entry = entry_pages[role]
                    page.goto(f"{BASE_URL}{entry}", wait_until="domcontentloaded")
                    page.wait_for_timeout(450)
                    page.evaluate("() => { window.__spaMarker = 'SPA_PERSISTENT_' + Date.now(); }")
                    initial_marker = page.evaluate("() => window.__spaMarker")

                    for route in routes:
                        page_errors.clear()
                        console_errors.clear()
                        failed_assets.clear()
                        page.evaluate("""(targetRoute) => {
                            let a = document.getElementById('__test_spa_link');
                            if (!a) {
                                a = document.createElement('a');
                                a.id = '__test_spa_link';
                                a.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;opacity:0.01;z-index:99999;';
                                document.body.appendChild(a);
                            }
                            a.href = targetRoute;
                            a.click();
                        }""", route)
                        target_path = route.split("?")[0]
                        try:
                            page.wait_for_function("(tp) => location.pathname === tp", arg=target_path, timeout=8000)
                        except Exception as e:
                            report["portal_spa_audit"].append({
                                "role": role, "vw": vw, "route": route, "error": f"Nav timeout: {e}"
                            })
                            page.goto(f"{BASE_URL}{entry}", wait_until="domcontentloaded")
                            page.wait_for_timeout(400)
                            page.evaluate(f"() => {{ window.__spaMarker = {json.dumps(initial_marker)}; }}")
                            continue

                        page.wait_for_timeout(180)
                        m = measure_dom(page)
                        issues = []
                        if m["spaMarker"] != initial_marker:
                            issues.append("FULL_RELOAD_OCCURRED")
                        if m["mainHeight"] < 50:
                            issues.append(f"TINY_MAIN:{m['mainHeight']}")
                        if m["overflowX"] > 2:
                            issues.append(f"OVERFLOW_X:{m['overflowX']}")
                        if vw <= 1024 and not m["visibleHamburger"]:
                            issues.append("MISSING_MOBILE_HAMBURGER")
                        if vw <= 1024 and m["chipActiveBg"] not in ("rgb(23, 107, 69)",):
                            issues.append(f"CHIP_BG:{m['chipActiveBg']}")
                        if m["stretchedButtons"]:
                            issues.append(f"STRETCHED_BTNS:{m['stretchedButtons']}")
                        if role == "teacher" and m["heroBodyCount"] > 0:
                            issues.append(f"TEACHER_HERO_BODY_PRESENT:{m['heroBodyCount']}")
                        if page_errors:
                            issues.append(f"PAGE_ERRORS:{page_errors}")
                        if console_errors:
                            issues.append(f"CONSOLE_ERRORS:{console_errors}")
                        if failed_assets:
                            issues.append(f"HTTP_4XX_5XX:{failed_assets}")

                        report["portal_spa_audit"].append({
                            "role": role,
                            "vw": vw,
                            "route": route,
                            "issues": issues,
                            "overflowX": m["overflowX"],
                            "mainHeight": m["mainHeight"],
                        })

                    ctx.close()

            # 2. 9-viewport audit + Direct vs SPA comparison across key routes in all portals
            key_pairs = [
                ("student", "/pages/student/student.html", "/pages/student/student-services.html"),
                ("student", "/pages/student/student.html", "/pages/shared/departments.html?portal=student"),
                ("student", "/pages/student/student.html", "/pages/student/student-calendar.html"),
                ("student", "/pages/student/student.html", "/pages/student/student-grades.html"),
                ("teacher", "/pages/teacher/teacher.html", "/pages/teacher/teacher-roster.html"),
                ("principal", "/pages/principal/principal.html", "/pages/principal/principal-classes.html"),
                ("admin", "/pages/admin/admin.html", "/pages/admin/admin-departments.html"),
            ]

            for role, start_url, dest_url in key_pairs:
                ctx = browser.new_context(viewport={"width": 390, "height": 844})
                page = ctx.new_page()
                seed_persona(page, role)
                for vw in VIEWPORTS_9:
                    page.set_viewport_size({"width": vw, "height": 844})
                    # Direct load
                    page.goto(f"{BASE_URL}{dest_url}", wait_until="domcontentloaded")
                    page.wait_for_timeout(250)
                    direct_m = measure_dom(page)

                    # SPA load
                    page.goto(f"{BASE_URL}{start_url}", wait_until="domcontentloaded")
                    page.wait_for_timeout(250)
                    page.evaluate("() => { window.__spaMarker = 'VP_SPA'; }")
                    page.evaluate("""(u) => {
                        const a = document.createElement('a');
                        a.href = u;
                        document.body.appendChild(a);
                        a.click();
                        a.remove();
                    }""", dest_url)
                    page.wait_for_function("(p) => location.pathname === p", arg=dest_url.split("?")[0], timeout=8000)
                    page.wait_for_timeout(180)
                    spa_m = measure_dom(page)

                    diffs = []
                    if spa_m["spaMarker"] != "VP_SPA":
                        diffs.append("NOT_SPA")
                    if abs(direct_m["overflowX"] - spa_m["overflowX"]) > 4 or spa_m["overflowX"] > 2:
                        diffs.append(f"OVERFLOW(dir={direct_m['overflowX']},spa={spa_m['overflowX']})")
                    if direct_m["subpageDir"] != spa_m["subpageDir"]:
                        diffs.append(f"SUBPAGE_DIR(dir={direct_m['subpageDir']},spa={spa_m['subpageDir']})")
                    if spa_m["stretchedButtons"]:
                        diffs.append(f"STRETCHED:{spa_m['stretchedButtons']}")
                    if role == "teacher" and spa_m["heroBodyCount"] > 0:
                        diffs.append(f"TEACHER_HERO_BODY:{spa_m['heroBodyCount']}")
                    report["viewport_9_audit"].append({
                        "vw": vw,
                        "dest": dest_url,
                        "diffs": diffs,
                        "direct_overflow": direct_m["overflowX"],
                        "spa_overflow": spa_m["overflowX"],
                    })
                ctx.close()

            # 3. Repeated navigation + sidebar toggle + Back/Forward stress test
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            page = ctx.new_page()
            seed_persona(page, "student")
            page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="domcontentloaded")
            page.wait_for_timeout(500)
            page.evaluate("() => { window.__spaMarker = 'STRESS_1'; }")

            for i in range(3):
                for u in ["/pages/student/student-services.html", "/pages/shared/departments.html?portal=student", "/pages/student/student-grades.html"]:
                    page.evaluate("(u) => { const a=document.createElement('a'); a.href=u; document.body.appendChild(a); a.click(); a.remove(); }", u)
                    page.wait_for_function("(p) => location.pathname === p", arg=u.split("?")[0], timeout=8000)
                    page.wait_for_timeout(150)

            # Open & close sidebar drawer cleanly after 9 SPA transitions (click scrim on right side outside drawer)
            page.locator('[data-action="toggle-sidebar"]:visible').first.click()
            page.wait_for_timeout(200)
            sidebar_opened = page.evaluate("() => document.body.classList.contains('sidebar-open')")
            page.mouse.click(360, 400)
            page.wait_for_timeout(200)
            sidebar_closed = page.evaluate("() => !document.body.classList.contains('sidebar-open')")

            # Back & Forward
            page.go_back()
            page.wait_for_function("() => location.pathname.includes('departments.html')", timeout=8000)
            page.wait_for_timeout(250)
            back_m = measure_dom(page)
            page.go_forward()
            page.wait_for_function("() => location.pathname.includes('student-grades.html')", timeout=8000)
            page.wait_for_timeout(250)
            fwd_m = measure_dom(page)

            report["lifecycle_tests"] = {
                "markerAfter9HopsAndBackFwd": fwd_m["spaMarker"],
                "sidebar_opened": sidebar_opened,
                "sidebar_closed": sidebar_closed,
                "back_subpageDir": back_m["subpageDir"],
                "back_overflowX": back_m["overflowX"],
                "fwd_overflowX": fwd_m["overflowX"],
            }
            ctx.close()
            browser.close()
    finally:
        with open(f"{OUT_DIR}/audit_report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    # Print compact summary
    failing_spa = [r for r in report["portal_spa_audit"] if r.get("issues") or r.get("error")]
    failing_vp = [r for r in report["viewport_9_audit"] if r.get("diffs")]
    print(f"SPA checks run: {len(report['portal_spa_audit'])}, failures: {len(failing_spa)}")
    for item in failing_spa[:40]:
        print("  FAIL SPA:", item)
    print(f"Viewport-9 checks run: {len(report['viewport_9_audit'])}, diffs: {len(failing_vp)}")
    for item in failing_vp[:40]:
        print("  DIFF VP9:", item)
    print("Lifecycle stress:", report["lifecycle_tests"])


if __name__ == "__main__":
    main()
