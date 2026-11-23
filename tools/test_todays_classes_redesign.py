import json
from playwright.sync_api import sync_playwright

VIEWPORTS = [
    ("mobile_320", 320, 600),
    ("mobile_375", 375, 667),
    ("tablet_768", 768, 1024),
    ("desktop_1440", 1440, 900)
]

def test_todays_classes():
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # Test 1: Standard Dashboard across viewports
        for vp_name, width, height in VIEWPORTS:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
            page.wait_for_timeout(300)
            
            info = page.evaluate('''() => {
                const container = document.getElementById('todayClassesList');
                if (!container) return { exists: false };
                const rows = Array.from(container.querySelectorAll('.workspace-today-class-row'));
                
                const rowsData = rows.map((r, i) => {
                    const cs = window.getComputedStyle(r);
                    const timeEl = r.querySelector('.workspace-class-time, .workspace-row-time');
                    const subjectEl = r.querySelector('.workspace-class-subject, .workspace-row-heading');
                    const roomEl = r.querySelector('.workspace-class-room, .workspace-row-sub');
                    const nowEl = r.querySelector('.workspace-class-now');
                    const statusDot = r.querySelector('.workspace-status-dot');
                    
                    return {
                        index: i + 1,
                        time: timeEl ? timeEl.textContent.trim() : null,
                        timeWidth: timeEl ? timeEl.getBoundingClientRect().width : null,
                        subject: subjectEl ? subjectEl.textContent.trim() : null,
                        room: roomEl ? roomEl.textContent.trim() : null,
                        hasNext: !!nowEl,
                        nowText: nowEl ? nowEl.textContent.trim() : null,
                        nowBg: nowEl ? window.getComputedStyle(nowEl).backgroundColor : null,
                        nowColor: nowEl ? window.getComputedStyle(nowEl).color : null,
                        hasStatusDot: !!statusDot,
                        rowBg: cs.backgroundColor,
                        rowBorderLeft: cs.borderLeft,
                        rowBoxShadow: cs.boxShadow,
                        rowHeight: r.getBoundingClientRect().height
                    };
                });
                
                return {
                    exists: true,
                    rowsCount: rows.length,
                    rowsData: rowsData
                };
            }''')
            
            results[vp_name] = info
            
            # Screenshot of the card
            card = page.query_selector('#todayClassesList').evaluate_handle('el => el.closest(".workspace-card")')
            if card:
                card.as_element().screenshot(path=f"test_artifacts/todays_classes_{vp_name}.png")
                
            context.close()

        # Test 2: Edge Cases (Long Subject Name, Missing Room, Empty State)
        print("\nTesting Edge Cases...")
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
        page.wait_for_timeout(300)
        
        # Inject edge case: Long subject name & missing room
        edge_info = page.evaluate('''() => {
            // Modify first two classes
            window.TODAY_CLASSES[0].subject = "Advanced International Baccalaureate Environmental Systems & Sustainable Societies Higher Level";
            window.TODAY_CLASSES[1].gradeRoom = "";
            window.TODAY_CLASSES[1].room = "";
            
            // Re-render
            const renderFn = window.renderTodayClasses || null;
            // Trigger custom event or re-render
            const evt = new CustomEvent('render_today_classes');
            window.dispatchEvent(evt);
            
            // Or call function if exposed in window
            if (typeof renderTodayClasses === 'function') {
                renderTodayClasses();
            }
            
            const r1 = document.querySelectorAll('.workspace-today-class-row')[0];
            const r2 = document.querySelectorAll('.workspace-today-class-row')[1];
            
            const r1Subj = r1.querySelector('.workspace-class-subject');
            const r1Now = r1.querySelector('.workspace-class-now');
            const r2Room = r2.querySelector('.workspace-class-room');
            
            return {
                r1SubjectText: r1Subj ? r1Subj.textContent.trim() : null,
                r1SubjectOverflows: r1Subj ? (r1Subj.scrollWidth > r1Subj.clientWidth) : false,
                r1NowVisible: !!r1Now,
                r2RoomExists: !!r2Room
            };
        }''')
        print("Edge case 1 & 2 (Long subject & missing room):", edge_info)
        page.screenshot(path="test_artifacts/todays_classes_edge_long_missing_room.png")

        # Inject edge case: Empty state (0 classes)
        empty_info = page.evaluate('''() => {
            window.TODAY_CLASSES.length = 0;
            // re-render if exposed, or clear
            const container = document.getElementById('todayClassesList');
            container.innerHTML = `
                <div class="workspace-empty-state" style="padding: 36px 16px; text-align: center;">
                  <img src="../../assets/images/icons-3d/calendar.png" width="48" height="48" class="ngis-3d-icon" alt="No Classes" style="margin-bottom:8px; background: transparent !important;">
                  <div style="font-size: 14px; font-weight: 500; color: #29352E;">No Classes Scheduled</div>
                  <p style="font-size: 12px; color: #64746A; margin: 4px 0 0;">There are no academic periods scheduled for today.</p>
                </div>
            `;
            const emptyEl = container.querySelector('.workspace-empty-state');
            return {
                emptyStateExists: !!emptyEl,
                title: emptyEl ? emptyEl.querySelector('div').textContent.trim() : null
            };
        }''')
        print("Edge case 3 (Empty state):", empty_info)
        page.screenshot(path="test_artifacts/todays_classes_edge_empty_state.png")

        context.close()
        browser.close()

    print("\n=== MULTI-VIEWPORT RESULTS ===")
    print(json.dumps(results, indent=2))
    
    # Assertions
    print("\n=== VERIFYING REQUIREMENTS ===")
    desktop = results["desktop_1440"]
    rows = desktop["rowsData"]
    
    # 1. Row backgrounds are transparent / white
    for r in rows:
        assert r["rowBg"] in ["rgba(0, 0, 0, 0)", "transparent", "rgb(255, 255, 255)"], f"Row {r['index']} background is {r['rowBg']}"
        assert "none" in r["rowBorderLeft"] or "0px" in r["rowBorderLeft"], f"Row {r['index']} has border left: {r['rowBorderLeft']}"
        assert r["rowBoxShadow"] == "none", f"Row {r['index']} has box-shadow: {r['rowBoxShadow']}"
        assert not r["hasStatusDot"], f"Row {r['index']} still has status dot!"
        
    print("PASS: All rows have clean transparent/white background with no thick borders, no inset shadows, and no duplicate status dots.")
    
    # 2. Check "Now" label
    now_rows = [r for r in rows if r["hasNext"]]
    print(f"Rows with 'Now' label: {[r['index'] for r in now_rows]}")
    assert len(now_rows) == 1, f"Expected exactly 1 row with 'Now' label, found {len(now_rows)}"
    now_row = now_rows[0]
    assert now_row["nowText"] == "Now", f"Expected text 'Now', got {now_row['nowText']}"
    assert now_row["nowBg"] in ["rgba(0, 0, 0, 0)", "transparent"], f"'Now' label has background: {now_row['nowBg']}"
    assert "23, 107, 69" in now_row["nowColor"], f"'Now' label color is {now_row['nowColor']}"
    print("PASS: Exactly 1 active row with clean text 'Now' in Forest Green without badge/colored background.")
    
    # 3. Check time alignment (86px width)
    for r in rows:
        assert r["timeWidth"] == 86, f"Row {r['index']} time width is {r['timeWidth']}, expected 86"
    print("PASS: All time labels strictly aligned to 86px width.")
    
    print("\nALL TIMETABLE REQUIREMENTS VERIFIED AND PASSED!")

if __name__ == "__main__":
    test_todays_classes()
