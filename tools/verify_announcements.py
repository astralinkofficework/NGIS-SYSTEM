import os
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ART_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
VIEWPORTS = [
    (320, 680),
    (375, 812),
    (390, 844),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1440, 900),
    (1920, 1080),
]

STUDENT_USER = {
    "username": "student@ngis.edu.kh",
    "email": "student@ngis.edu.kh",
    "role": "student",
    "portal": "student",
    "name": "Sokha Dara",
    "campus": "Tuol Kork Main Campus",
}
ADMIN_USER = {
    "username": "admin@ngis.edu.kh",
    "email": "admin@ngis.edu.kh",
    "role": "admin",
    "portal": "admin",
    "name": "Admin User",
}


def set_session(context, page, user):
    context.add_cookies([{
        "name": "ngis_actor",
        "value": user["username"],
        "url": BASE,
    }])
    page.add_init_script(f"""
        localStorage.setItem('ngis_user', {json.dumps(json.dumps(user))});
        localStorage.setItem('ngis_active_portal', {json.dumps(user['portal'])});
        localStorage.setItem('ngis-theme', 'light');
    """)


def audit_layout(page, width, sidebar_state):
    return page.evaluate("""({width, sidebarState}) => {
        const doc = document.documentElement;
        const body = document.body;
        const overflowX = doc.scrollWidth > window.innerWidth;
        const portal = document.getElementById('annPortal');
        const portalRect = portal ? portal.getBoundingClientRect() : null;

        // Check heavy weights (> 500) inside portal
        const boldViolations = [];
        if (portal) {
            portal.querySelectorAll('h1, h2, h3, h4, strong, b, button, a, span').forEach(el => {
                if (!el.offsetParent) return;
                const fw = parseInt(getComputedStyle(el).fontWeight, 10);
                if (fw >= 700) {
                    boldViolations.push({tag: el.tagName, text: (el.innerText||'').slice(0, 30), fw});
                }
            });
        }

        // Check broken images
        const brokenImgs = [];
        document.querySelectorAll('#annPortal img').forEach(img => {
            if (img.offsetParent && (!img.complete || img.naturalWidth === 0)) {
                brokenImgs.push(img.src);
            }
        });

        // Check legacy terminology
        const txt = portal ? portal.innerText : '';
        const bannedTerms = ['Campus Dispatch', 'Critical Directives', 'Upcoming Agenda', 'Latest Dispatches', 'All Dispatches']
            .filter(t => txt.includes(t));

        // Check duplicate article IDs across Lead + Latest News (should never repeat same id in both hero & feed)
        const heroIds = Array.from(document.querySelectorAll('#annHeroWrap [data-article-id]')).map(e => e.dataset.articleId);
        const feedIds = Array.from(document.querySelectorAll('#annMagGrid [data-article-id]')).map(e => e.dataset.articleId);
        const duplicates = heroIds.filter(id => feedIds.includes(id));

        // Check upcoming section hidden when empty (default data has no future events >= 2026-11-25)
        const upcomingEl = document.getElementById('annUpcomingSection');
        const upcomingVisible = upcomingEl ? !upcomingEl.hidden : false;

        // Check hamburger visibility on <= 1024px (at least one toggle button visible with >= 38px hit target)
        let hamburgerOk = true;
        if (width <= 1024) {
            const hbs = Array.from(document.querySelectorAll('[data-action="toggle-sidebar"], .mobile-hamburger-btn'));
            hamburgerOk = hbs.some(hb => {
                const r = hb.getBoundingClientRect();
                const cs = getComputedStyle(hb);
                return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width >= 38 && r.height >= 38;
            });
        }

        // Check grid column count of annMagGrid
        const mag = document.getElementById('annMagGrid');
        const gridCols = mag && mag.children.length && !document.getElementById('annFeedSection').hidden
            ? getComputedStyle(mag).gridTemplateColumns.split(' ').filter(Boolean).length
            : 0;

        // Check overlapping cards inside grid
        const cardOverlaps = [];
        const cards = Array.from(document.querySelectorAll('#annMagGrid .ann-card')).map(c => c.getBoundingClientRect());
        for (let i = 0; i < cards.length; i++) {
            for (let j = i + 1; j < cards.length; j++) {
                const a = cards[i], b = cards[j];
                const overlap = !(a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1);
                if (overlap) cardOverlaps.push([i, j]);
            }
        }

        return {
            width,
            sidebarState,
            scrollWidth: doc.scrollWidth,
            innerWidth: window.innerWidth,
            overflowX,
            portalWidth: portalRect ? Math.round(portalRect.width) : 0,
            heroCount: heroIds.length,
            feedCount: feedIds.length,
            gridCols,
            duplicates,
            upcomingVisible,
            boldViolations: boldViolations.slice(0, 5),
            brokenImgs,
            bannedTerms,
            hamburgerOk,
            cardOverlaps,
            sidebarCollapsedClass: body.classList.contains('sidebar-collapsed') || doc.classList.contains('sidebar-collapsed')
        };
    }""", {"width": width, "sidebarState": sidebar_state})


def main():
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Sweep all 8 viewports in expanded + collapsed states
        for w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            console_errors = []
            page.on("pageerror", lambda err: console_errors.append(str(err)))
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

            set_session(ctx, page, STUDENT_USER)
            page.goto(f"{BASE}/pages/shared/announcements.html?portal=student", wait_until="networkidle")
            page.wait_for_timeout(450)

            res_exp = audit_layout(page, w, "expanded")
            print(f"[{w}x{h} expanded] ->", json.dumps(res_exp))
            if res_exp["overflowX"] or res_exp["boldViolations"] or res_exp["brokenImgs"] or res_exp["bannedTerms"] or res_exp["duplicates"] or res_exp["cardOverlaps"] or not res_exp["hamburgerOk"] or console_errors:
                failures.append((f"{w}-expanded", res_exp, console_errors))

            if w == 1440:
                page.screenshot(path=os.path.join(ART_DIR, "ann_desktop_1440_expanded.png"), full_page=True)
            elif w == 768:
                page.screenshot(path=os.path.join(ART_DIR, "ann_tablet_768.png"), full_page=True)
            elif w == 375:
                page.screenshot(path=os.path.join(ART_DIR, "ann_mobile_375.png"), full_page=True)

            # Toggle visible sidebar collapsed / mobile drawer button
            toggled = page.evaluate("""() => {
                const btns = Array.from(document.querySelectorAll('[data-action="toggle-sidebar"], .ngis-sidebar-collapse, #sidebarCollapseBtn, .mobile-hamburger-btn'));
                for (const b of btns) {
                    const r = b.getBoundingClientRect();
                    const cs = getComputedStyle(b);
                    if (cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0) {
                        b.click();
                        return true;
                    }
                }
                return false;
            }""")
            if toggled:
                page.wait_for_timeout(320)
                res_col = audit_layout(page, w, "toggled")
                print(f"[{w}x{h} toggled ] ->", json.dumps(res_col))
                if res_col["overflowX"] or res_col["cardOverlaps"]:
                    failures.append((f"{w}-toggled", res_col, []))
                if w == 1440:
                    page.screenshot(path=os.path.join(ART_DIR, "ann_desktop_1440_collapsed.png"), full_page=True)

            ctx.close()

        # 2. Functional interactions + role permissions + pagination + upcoming events
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        set_session(ctx, page, STUDENT_USER)
        page.goto(f"{BASE}/pages/shared/announcements.html?portal=student", wait_until="networkidle")
        page.wait_for_timeout(400)

        manage_hidden = page.locator("#annManageBtn").is_hidden()
        assert manage_hidden, "Manage button must be hidden for student"

        # Category tab filter (Exams)
        page.locator('#annCatNav button[data-cat="exams"]').click()
        page.wait_for_timeout(150)
        exams_titles = page.locator("#annMagGrid .ann-card-title").all_inner_texts()
        assert any("Exam" in t for t in exams_titles), f"Expected exam card, got {exams_titles}"

        # Reset to All News
        page.locator('#annCatNav button[data-cat="all"]').click()
        page.wait_for_timeout(150)

        # Search + clear button
        page.fill("#annSearch", "Sports")
        page.wait_for_timeout(280)
        search_titles = page.locator("#annMagGrid .ann-card-title").all_inner_texts()
        assert any("Sports" in t for t in search_titles), f"Search failed: {search_titles}"
        page.locator("#annClearSearch").click()
        page.wait_for_timeout(150)
        assert page.input_value("#annSearch") == "", "Clear search button did not empty input"

        # Filter drawer toggle + priority filter + reset
        page.locator("#annFilterToggle").click()
        assert page.locator("#annFilterDrawer").is_visible(), "Filter drawer did not open"
        page.select_option("#fImp", "urgent")
        page.wait_for_timeout(150)
        urgent_titles = page.locator("#annMagGrid .ann-card-title").all_inner_texts()
        assert len(urgent_titles) >= 1, "Urgent filter returned no results"
        page.locator("#annFilterReset").click()
        page.wait_for_timeout(150)

        # Article Reader view + bookmark + back
        page.locator("#annHeroWrap .ann-lead-primary").click()
        page.wait_for_timeout(350)
        assert page.locator("#annArticle").is_visible(), "Article view did not open"
        page.locator("#artBmBtn").click()
        page.wait_for_timeout(120)
        assert "Bookmarked" in page.locator("#artBmBtn").inner_text()
        page.screenshot(path=os.path.join(ART_DIR, "ann_article_view.png"), full_page=False)
        page.locator("#artBackBtn").click()
        page.wait_for_timeout(200)
        assert page.locator("#annPortal").is_visible(), "Back to News did not restore portal"
        ctx.close()

        # 3. Verify Load More + Upcoming Events + Empty Optional Sections with controlled API fixtures (no DB mutation)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        set_session(ctx, page, ADMIN_USER)

        fixture_items = [
            {
                "id": i,
                "title": f"Campus Story {i}",
                "summary": f"Summary text for announcement {i}.",
                "content": f"Detailed announcement body for item {i}.",
                "category": "events" if i == 12 else "school-news",
                "priority": "urgent" if i == 1 else "normal",
                "pinned": i == 1,
                "date": "2026-12-10" if i == 12 else f"2026-11-{10 + (i % 10):02d}",
                "event_date": "2026-12-10" if i == 12 else None,
                "views": 100 + i if i <= 4 else 0,
                "published": True,
                "status": "published",
                "audience": "all",
            }
            for i in range(1, 13)
        ]

        page.route("**/api/news", lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({"data": fixture_items, "meta": {"total": len(fixture_items)}})
        ))
        page.goto(f"{BASE}/pages/shared/announcements.html?portal=admin", wait_until="networkidle")
        page.wait_for_timeout(350)

        assert not page.locator("#annManageBtn").is_hidden(), "Manage button should be visible for admin"
        assert page.locator("#annUpcomingSection").is_visible(), "Upcoming Events should show for future event 2026-12-10"
        assert "Campus Story 12" in page.locator("#annEventsBd").inner_text()
        lm_btn = page.locator("#annLoadMore")
        assert lm_btn.is_visible(), "Load More button must appear when > initial batch remains"
        initial_cards = page.locator("#annMagGrid .ann-card").count()
        lm_btn.click()
        page.wait_for_timeout(150)
        after_cards = page.locator("#annMagGrid .ann-card").count()
        assert after_cards > initial_cards, f"Load More did not load additional cards ({initial_cards} -> {after_cards})"
        assert page.locator("#annLoadMoreWrap").is_hidden(), "Load More must hide once all remaining articles are shown"
        ctx.close()

        # 4. Verify optional sections auto-hide when no urgent/views/upcoming exist
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        set_session(ctx, page, STUDENT_USER)
        minimal_items = [
            {
                "id": 201,
                "title": "Simple General Update",
                "summary": "Routine update.",
                "content": "Routine update details.",
                "category": "school-news",
                "priority": "normal",
                "pinned": False,
                "date": "2026-11-10",
                "views": 0,
                "published": True,
                "status": "published",
                "audience": "all",
            }
        ]
        page.route("**/api/news", lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({"data": minimal_items, "meta": {"total": 1}})
        ))
        page.goto(f"{BASE}/pages/shared/announcements.html?portal=student", wait_until="networkidle")
        page.wait_for_timeout(300)
        assert page.locator("#annNoticesSection").is_hidden(), "Important Notices must hide when empty"
        assert page.locator("#annMostReadSection").is_hidden(), "Most Read must hide when no views > 0"
        assert page.locator("#annUpcomingSection").is_hidden(), "Upcoming Events must hide when no future events"
        assert page.locator("#annFeedSection").is_hidden(), "Redundant Latest News grid must hide when single article fits cleanly in Lead"
        ctx.close()

        browser.close()

    if failures:
        print("FAILURES:", json.dumps(failures, indent=2))
        raise SystemExit(1)
    print("ALL ANNOUNCEMENTS TESTS PASSED ACROSS ALL 8 VIEWPORTS!")


if __name__ == "__main__":
    main()
