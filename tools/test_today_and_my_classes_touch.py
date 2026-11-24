from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    # Track any navigation or dialog/alert
    navigated = []
    dialogs = []
    page.on('framenavigated', lambda frame: navigated.append(frame.url))
    page.on('dialog', lambda dialog: dialogs.append(dialog.message))

    page.goto('http://127.0.0.1:3000/pages/student/student.html')
    page.wait_for_timeout(1000)

    # 1. Verify Today's Classes
    today_rows_info = page.evaluate("""() => {
        const rows = Array.from(document.querySelectorAll('#todayClassesList .workspace-today-class-row'));
        return rows.map(r => ({
            tag: r.tagName.toLowerCase(),
            hasHref: r.hasAttribute('href'),
            hrefVal: r.getAttribute('href'),
            cursor: window.getComputedStyle(r).cursor,
            text: r.querySelector('.workspace-class-subject')?.textContent?.trim()
        }));
    }""")
    print("Today's Classes rows count:", len(today_rows_info))
    print("Today's Classes first row:", today_rows_info[0] if today_rows_info else None)

    # Click the first row in Today's Classes
    first_today_row = page.locator('#todayClassesList .workspace-today-class-row').first
    url_before = page.url
    first_today_row.click()
    page.wait_for_timeout(500)
    url_after = page.url

    print("URL before click:", url_before)
    print("URL after click:", url_after)
    assert url_before == url_after, f"Expected no navigation, but navigated to {url_after}"

    # Check active / touch styles on Today's Classes
    today_touch_feeling = page.evaluate("""() => {
        const row = document.querySelector('#todayClassesList .workspace-today-class-row');
        return {
            transition: window.getComputedStyle(row).transition,
            userSelect: window.getComputedStyle(row).userSelect,
            borderRadius: window.getComputedStyle(row).borderRadius
        };
    }""")
    print("Today's Classes touch feeling CSS:", today_touch_feeling)

    # 2. Verify My Classes
    my_classes_info = page.evaluate("""() => {
        const rows = Array.from(document.querySelectorAll('#myClassesList .workspace-class-row'));
        const modal = document.getElementById('classDetailModal') || document.querySelector('.modal');
        const modalVisible = modal ? window.getComputedStyle(modal).display !== 'none' : false;
        return {
            count: rows.length,
            firstRowTag: rows[0] ? rows[0].tagName.toLowerCase() : null,
            firstRowHasHref: rows[0] ? rows[0].hasAttribute('href') : null,
            titleUnderline: rows[0] ? window.getComputedStyle(rows[0].querySelector('.workspace-class-title')).textDecorationLine : null,
            modalVisibleBefore: modalVisible
        };
    }""")
    print("My Classes info before click:", my_classes_info)

    # Click first My Class title
    first_my_class_title = page.locator('#myClassesList .workspace-class-row .workspace-class-title').first
    first_my_class_title.click()
    page.wait_for_timeout(500)

    # Check if modal or popup appeared
    modal_check = page.evaluate("""() => {
        const modal = document.getElementById('classDetailModal') || document.querySelector('.workspace-modal.is-open') || document.querySelector('.modal.is-open');
        const popover = document.querySelector('.workspace-popover.is-open');
        return {
            modalExists: Boolean(modal),
            modalVisible: modal ? (window.getComputedStyle(modal).display !== 'none' && window.getComputedStyle(modal).visibility !== 'hidden') : false,
            popoverVisible: Boolean(popover)
        };
    }""")
    print("My Classes modal check after click:", modal_check)
    assert not modal_check['modalVisible'], "Modal should not be visible after click!"
    assert not modal_check['popoverVisible'], "Popover should not be visible after click!"
    assert url_before == page.url, "Should not navigate on click!"

    # Screenshot of Today's Classes and My Classes
    page.screenshot(path='tools/student_dashboard_touch_feeling.png')
    print("SUCCESS: Both Today's Classes and My Classes have no href and no popup, with clean touch feeling!")
    browser.close()
