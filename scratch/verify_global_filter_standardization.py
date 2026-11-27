from playwright.sync_api import sync_playwright

def verify_controls():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        
        # Test pages across desktop (1440x900)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        
        # 1. Student Exams
        print("\n==================== 1. STUDENT EXAMS ====================")
        page.goto("http://127.0.0.1:3000/pages/student/student-exams.html")
        page.wait_for_timeout(800)
        exams_info = page.evaluate("""() => {
            const selects = Array.from(document.querySelectorAll('#examDeptFilter, #examSubjectFilter, #examTypeFilter, #examStatusFilter'));
            const search = document.querySelector('.exam-search-box');
            return {
                selectHeights: selects.map(s => ({ id: s.id, h: s.offsetHeight, br: window.getComputedStyle(s).borderRadius })),
                searchHeight: search ? search.offsetHeight : null
            };
        }""")
        print("Exams select heights:", exams_info['selectHeights'])
        print("Exams search box height:", exams_info['searchHeight'])
        for s in exams_info['selectHeights']:
            assert s['h'] == 44, f"Select #{s['id']} height is {s['h']}px, expected 44px"
        assert exams_info['searchHeight'] == 44, f"Search box height is {exams_info['searchHeight']}px, expected 44px"
        
        # 2. Teacher Roster
        print("\n==================== 2. TEACHER ROSTER ====================")
        page.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html")
        page.wait_for_timeout(800)
        roster_info = page.evaluate("""() => {
            const classSel = document.getElementById('rosterClassFilter');
            const statusSel = document.getElementById('rosterStatusFilter');
            const sortSel = document.getElementById('rosterSortBy');
            
            // Check sibling chevron visibility (must be hidden to avoid duplicate arrow)
            const classChevron = classSel.parentElement.querySelector('.material-symbols-outlined');
            const chevronVis = classChevron ? window.getComputedStyle(classChevron).display : 'none';
            
            return {
                classText: classSel.options[classSel.selectedIndex].text,
                statusText: statusSel.options[statusSel.selectedIndex].text,
                sortText: sortSel.options[sortSel.selectedIndex].text,
                classHeight: classSel.offsetHeight,
                statusHeight: statusSel.offsetHeight,
                sortHeight: sortSel.offsetHeight,
                siblingChevronDisplay: chevronVis
            };
        }""")
        print("Roster Labels:")
        print("  Class Label:", roster_info['classText'])
        print("  Status Label:", roster_info['statusText'])
        print("  Sort Label:", roster_info['sortText'])
        print("  Heights:", roster_info['classHeight'], roster_info['statusHeight'], roster_info['sortHeight'])
        print("  Sibling Chevron Display:", roster_info['siblingChevronDisplay'])
        
        assert "(Selected)" not in roster_info['classText'], "Redundant (Selected) found in class filter!"
        assert "(Active)" not in roster_info['statusText'], "Redundant (Active) found in status filter!"
        assert roster_info['classHeight'] == 44, f"Class filter height is {roster_info['classHeight']}px"
        assert roster_info['statusHeight'] == 44, f"Status filter height is {roster_info['statusHeight']}px"
        assert roster_info['sortHeight'] == 44, f"Sort filter height is {roster_info['sortHeight']}px"
        assert roster_info['siblingChevronDisplay'] == 'none', "Sibling chevron is visible causing duplicate arrows!"
        
        # Test roster filtering functionality
        page.select_option("#rosterClassFilter", "10B")
        page.wait_for_timeout(300)
        filter_count = page.evaluate("() => document.querySelectorAll('#rosterTableBody tr').length")
        print(f"  Rows rendered after selecting 10B: {filter_count}")
        page.select_option("#rosterClassFilter", "ALL")
        page.wait_for_timeout(300)
        all_count = page.evaluate("() => document.querySelectorAll('#rosterTableBody tr').length")
        print(f"  Rows rendered after selecting ALL: {all_count}")
        assert all_count >= filter_count, "Filtering logic failed"

        # 3. Teacher Submissions
        print("\n==================== 3. TEACHER SUBMISSIONS ====================")
        page.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html")
        page.wait_for_timeout(800)
        asgn_info = page.evaluate("""() => {
            const sel = document.getElementById('selectAssignment');
            return {
                text: sel.options[sel.selectedIndex].text,
                h: sel.offsetHeight
            };
        }""")
        print("Assignment selector text:", asgn_info['text'])
        print("Assignment selector height:", asgn_info['h'])
        assert "(Active)" not in asgn_info['text'], "Redundant (Active) in assignment selector!"
        assert asgn_info['h'] == 44, f"Assignment selector height is {asgn_info['h']}px"
        
        # 4. Admin News
        print("\n==================== 4. ADMIN NEWS ====================")
        page.goto("http://127.0.0.1:3000/pages/admin/admin-news.html")
        page.wait_for_timeout(800)
        news_info = page.evaluate("""() => {
            const selects = Array.from(document.querySelectorAll('.toolbar-select'));
            const search = document.getElementById('tableSearchInput');
            return {
                selectHeights: selects.map(s => s.offsetHeight),
                searchHeight: search ? search.offsetHeight : null
            };
        }""")
        print("Admin news select heights:", news_info['selectHeights'])
        print("Admin news search height:", news_info['searchHeight'])
        for h in news_info['selectHeights']:
            assert h == 44, f"Admin news select height is {h}px, expected 44px"
        assert news_info['searchHeight'] == 44, f"Admin news search height is {news_info['searchHeight']}px"

        # 5. Mobile Responsiveness (375x812)
        print("\n==================== 5. MOBILE RESPONSIVENESS (375px) ====================")
        page_m = browser.new_page(viewport={"width": 375, "height": 812})
        for test_url, name in [
            ("http://127.0.0.1:3000/pages/student/student-exams.html", "Student Exams"),
            ("http://127.0.0.1:3000/pages/teacher/teacher-roster.html", "Teacher Roster"),
            ("http://127.0.0.1:3000/pages/admin/admin-news.html", "Admin News")
        ]:
            page_m.goto(test_url)
            page_m.wait_for_timeout(800)
            m_info = page_m.evaluate("""() => {
                const bodyW = document.body.offsetWidth;
                const scrollW = document.documentElement.scrollWidth;
                const selects = Array.from(document.querySelectorAll('select:not([hidden])')).filter(s => s.offsetHeight > 0);
                return {
                    bodyW,
                    scrollW,
                    hasHScroll: scrollW > bodyW + 1,
                    firstSelectH: selects[0] ? selects[0].offsetHeight : null,
                    firstSelectW: selects[0] ? selects[0].offsetWidth : null
                };
            }""")
            print(f"Mobile {name}: bodyW={m_info['bodyW']}, scrollW={m_info['scrollW']}, hasHScroll={m_info['hasHScroll']}")
            print(f"  Select Height: {m_info['firstSelectH']}px, Width: {m_info['firstSelectW']}px")
            assert not m_info['hasHScroll'], f"Horizontal scrollbar detected on mobile {name}!"
            assert m_info['firstSelectH'] == 44, f"Select height on mobile is {m_info['firstSelectH']}px, expected 44px"
            assert m_info['firstSelectW'] > 100, f"Select width on mobile too small: {m_info['firstSelectW']}px"
        
        browser.close()
        print("\n✅ ALL GLOBAL FILTER & DROPDOWN STANDARDIZATION TESTS PASSED 100% PERFECTLY!")

if __name__ == "__main__":
    verify_controls()
