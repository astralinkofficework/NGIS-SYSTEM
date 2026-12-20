"""Focused interaction regressions for global NGIS menus, sheets and profile panels.

Run with: py -3.14 tests/test_dropdown_overlay_regression.py
Requires the local NGIS app at NGIS_BASE_URL (default http://127.0.0.1:3000).
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")

USERS = {
    "student": {"id": "qa-student", "name": "QA Student", "role": "student"},
    "teacher": {"id": "qa-teacher", "name": "QA Teacher", "role": "teacher"},
    "admin": {"id": "qa-admin", "name": "QA Admin", "role": "admin"},
}

passed = 0
failed = []


def check(condition, label, detail=""):
    global passed
    if condition:
        passed += 1
    else:
        failed.append(f"{label}: {detail}" if detail else label)
        print(f"  [FAIL] {label}" + (f" -> {detail}" if detail else ""))


def visit(page, role, path):
    user = USERS.get(role)
    if user:
        page.add_init_script(f"""() => {{
          localStorage.setItem('ngis_user', JSON.stringify({json.dumps(user)}));
          localStorage.setItem('user', JSON.stringify({json.dumps(user)}));
          localStorage.setItem('ngis_role', {json.dumps(role)});
          localStorage.setItem('role', {json.dumps(role)});
          localStorage.setItem('ngis_active_portal', {json.dumps(role)});
          localStorage.setItem('ngis_token', 'qa-token');
        }}""")
    page.goto(f"{BASE}{path}", wait_until="domcontentloaded", timeout=25000)
    try:
        page.wait_for_load_state("networkidle", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(180)


def test_native_sheet_lifecycle(browser):
    page = browser.new_page(viewport={"width": 375, "height": 812})
    visit(page, "student", "/pages/student/student.html")
    result = page.evaluate("""() => {
      const trigger = document.createElement('button');
      trigger.type = 'button';
      trigger.id = '__sheetTrigger';
      trigger.textContent = 'Open options';
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-haspopup', 'dialog');
      trigger.setAttribute('aria-controls', 'prior-controls');
      document.body.appendChild(trigger);
      trigger.focus();
      window.__allowSheetClose = false;
      const api = NGIS_SHEET.open({
        title: 'Dropdown Regression Sheet',
        trigger,
        content: '<button type="button" id="__sheetFirst">First option</button><button type="button" id="__sheetLast">Last option</button>',
        onBeforeClose: () => window.__allowSheetClose
      });
      const dialog = document.querySelector('.ngis-sheet-backdrop[role="dialog"]');
      const labelledBy = dialog && dialog.getAttribute('aria-labelledby');
      const title = labelledBy && document.getElementById(labelledBy);
      const firstControls = trigger.getAttribute('aria-controls');
      const blockedClose = NGIS_SHEET.close();
      const blockedReplacement = NGIS_SHEET.open({ title: 'Must Not Replace', content: 'blocked' });
      const keptOriginal = Boolean(document.querySelector('.ngis-sheet-title') && document.querySelector('.ngis-sheet-title').textContent === 'Dropdown Regression Sheet');
      window.__allowSheetClose = true;
      return {
        api: Boolean(api), dialog: Boolean(dialog), labelled: Boolean(title && title.textContent === 'Dropdown Regression Sheet'),
        controlsChanged: firstControls !== 'prior-controls', expanded: trigger.getAttribute('aria-expanded'),
        blockedClose, blockedReplacement: blockedReplacement === null, keptOriginal,
        locked: Boolean(NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked())
      };
    }""")
    check(result["api"] and result["dialog"] and result["labelled"], "sheet: dialog has a valid visible title association", str(result))
    check(result["controlsChanged"] and result["expanded"] == "true", "sheet: trigger ARIA state points to active sheet", str(result))
    check(result["blockedClose"] is False and result["blockedReplacement"] and result["keptOriginal"], "sheet: unsaved-close guard prevents replacement", str(result))
    check(result["locked"], "sheet: shared scroll lock acquired", str(result))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    after = page.evaluate("""() => {
      const trigger = document.getElementById('__sheetTrigger');
      return {
        closed: !NGIS_SHEET.isOpen(), expanded: trigger.getAttribute('aria-expanded'),
        controls: trigger.getAttribute('aria-controls'), popup: trigger.getAttribute('aria-haspopup'),
        focused: document.activeElement === trigger,
        locked: NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked()
      };
    }""")
    check(after["closed"] and after["expanded"] == "false", "sheet: Escape closes and collapses trigger", str(after))
    check(after["controls"] == "prior-controls" and after["popup"] == "dialog", "sheet: close restores original trigger associations", str(after))
    check(after["focused"] and not after["locked"], "sheet: close restores focus and releases its lock", str(after))
    page.close()


def test_menu_respects_modal_focus_scope(browser):
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    visit(page, "teacher", "/pages/teacher/teacher-roster.html")
    modal = page.evaluate("""() => {
      const dialog = document.createElement('section');
      dialog.id = '__menuModal';
      dialog.setAttribute('role', 'dialog');
      dialog.setAttribute('aria-modal', 'true');
      dialog.setAttribute('aria-label', 'Menu test dialog');
      dialog.style.cssText = 'position:fixed;left:80px;top:80px;width:400px;height:260px;background:white;z-index:12000;padding:20px;';
      dialog.innerHTML = '<button id="__beforeMenu">Before</button><button id="__menuTrigger" aria-haspopup="menu" aria-expanded="false">Open menu</button><button id="__afterMenu">After</button>';
      document.body.appendChild(dialog);
      const trigger = dialog.querySelector('#__menuTrigger');
      NGIS_MENU.open({
        trigger,
        title: 'Modal actions',
        items: [{ value: 'first', label: 'First action' }, { value: 'second', label: 'Second action' }]
      });
      return {
        open: NGIS_MENU.isOpen(),
        expanded: trigger.getAttribute('aria-expanded'),
        controlled: Boolean(document.getElementById(trigger.getAttribute('aria-controls'))),
        menuFocus: Boolean(document.activeElement.closest('.ngis-menu'))
      };
    }""")
    page.wait_for_timeout(80)
    modal["menuFocus"] = page.evaluate("() => Boolean(document.querySelector('.ngis-menu.is-open')?.contains(document.activeElement))")
    check(modal["open"] and modal["expanded"] == "true" and modal["controlled"] and modal["menuFocus"], "menu: opens with focus and trigger relationships", str(modal))
    page.keyboard.press("Tab")
    tab_result = page.evaluate("""() => ({
      closed: !NGIS_MENU.isOpen(),
      withinModal: Boolean(document.getElementById('__menuModal').contains(document.activeElement)),
      target: document.activeElement.id
    })""")
    check(tab_result["closed"] and tab_result["withinModal"] and tab_result["target"] == "__afterMenu", "menu: Tab advances within containing modal", str(tab_result))

    page.evaluate("""() => {
      const trigger = document.getElementById('__menuTrigger');
      NGIS_MENU.open({ trigger, title: 'Modal actions', items: [{ label: 'First action' }, { label: 'Second action' }] });
    }""")
    page.wait_for_timeout(80)
    page.keyboard.press("Shift+Tab")
    shift_result = page.evaluate("""() => ({
      closed: !NGIS_MENU.isOpen(),
      withinModal: Boolean(document.getElementById('__menuModal').contains(document.activeElement)),
      target: document.activeElement.id
    })""")
    check(shift_result["closed"] and shift_result["withinModal"] and shift_result["target"] == "__beforeMenu", "menu: Shift+Tab remains inside containing modal", str(shift_result))
    page.close()


def test_menu_short_landscape_and_mobile_sheet(browser):
    page = browser.new_page(viewport={"width": 667, "height": 375})
    visit(page, "admin", "/pages/admin/admin-settings.html")
    short = page.evaluate("""() => {
      const trigger = document.createElement('button');
      trigger.id = '__shortMenuTrigger';
      trigger.textContent = 'Actions';
      trigger.style.cssText = 'position:fixed;right:8px;bottom:8px;z-index:900;';
      document.body.appendChild(trigger);
      NGIS_MENU.open({ trigger, title: 'Short viewport menu', items: [
        { label: 'First action' }, { label: 'Second action with a long label that should wrap safely' },
        { label: 'Third action' }, { label: 'Fourth action' }
      ] });
      const menu = document.querySelector('.ngis-menu.is-open');
      const r = menu && menu.getBoundingClientRect();
      return { open: NGIS_MENU.isOpen(), inBounds: Boolean(r && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight), height: r ? r.height : 0, wrapped: Boolean(menu && getComputedStyle(menu.querySelector('.ngis-menu-label')).whiteSpace === 'normal') };
    }""")
    page.wait_for_timeout(80)
    short = page.evaluate("""() => {
      const menu = document.querySelector('.ngis-menu.is-open');
      const r = menu && menu.getBoundingClientRect();
      return { open: Boolean(menu), inBounds: Boolean(r && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight), height: r ? r.height : 0, wrapped: Boolean(menu && getComputedStyle(menu.querySelector('.ngis-menu-label')).whiteSpace === 'normal') };
    }""")
    check(short["open"] and short["inBounds"] and short["height"] > 0, "menu: clamped and usable in 667x375 landscape", str(short))
    check(short["wrapped"], "menu: long labels wrap rather than truncate", str(short))
    page.keyboard.press("Escape")
    page.wait_for_timeout(180)

    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(80)
    sheet = page.evaluate("""() => {
      const trigger = document.getElementById('__shortMenuTrigger');
      NGIS_MENU.open({ trigger, title: 'Choose a sort', selectedValue: 'new', mobileSheet: true, items: [
        { value: 'new', label: 'Newest' }, { value: 'old', label: 'Oldest' }
      ] });
      const dialog = document.querySelector('.ngis-sheet-backdrop[role="dialog"]');
      const list = dialog && dialog.querySelector('[role="listbox"]');
      return {
        open: NGIS_SHEET.isOpen(), expanded: trigger.getAttribute('aria-expanded'), popup: trigger.getAttribute('aria-haspopup'),
        labelled: Boolean(dialog && document.getElementById(dialog.getAttribute('aria-labelledby'))),
        listbox: Boolean(list && list.querySelectorAll('[role="option"][aria-selected]').length === 2),
        selected: list ? list.querySelector('[aria-selected="true"]')?.textContent.trim() : null
      };
    }""")
    check(sheet["open"] and sheet["expanded"] == "true" and sheet["popup"] == "dialog", "menu: mobile sheet advertises dialog state", str(sheet))
    check(sheet["labelled"] and sheet["listbox"] and sheet["selected"] == "Newest", "menu: selection sheet exposes labelled listbox semantics", str(sheet))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    restored = page.evaluate("""() => {
      const trigger = document.getElementById('__shortMenuTrigger');
      return {
        closed: !NGIS_SHEET.isOpen(),
        expanded: trigger.getAttribute('aria-expanded'),
        popup: trigger.getAttribute('aria-haspopup'),
        controls: trigger.hasAttribute('aria-controls'),
        locked: NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked()
      };
    }""")
    check(restored["closed"] and restored["expanded"] == "false" and restored["popup"] == "menu", "menu: mobile sheet restores menu popup semantics", str(restored))
    check(not restored["controls"] and not restored["locked"], "menu: mobile sheet clears its relationship and releases lock", str(restored))
    page.close()


def test_mobile_select_sheet_focus_and_restore(browser):
    page = browser.new_page(viewport={"width": 375, "height": 812})
    visit(page, "student", "/pages/student/student-exams.html")
    trigger = page.locator("#examSubjectFilter").locator("xpath=..").locator(".ngis-dd-trigger")
    check(trigger.count() == 1, "select: representative enhanced select is present")
    if trigger.count():
        trigger.click()
        page.wait_for_timeout(320)
        opened = page.evaluate("""() => {
          const sheet = document.querySelector('.ngis-dd-sheet');
          const trigger = document.querySelector('#examSubjectFilter').closest('.ngis-dd').querySelector('.ngis-dd-trigger');
          return {
            open: Boolean(document.querySelector('.ngis-dd-sheet-backdrop.is-open')),
            focusedInSheet: Boolean(sheet && sheet.contains(document.activeElement)),
            hasDialogName: Boolean(document.querySelector('.ngis-dd-sheet-backdrop').getAttribute('aria-labelledby')),
            expanded: trigger.getAttribute('aria-expanded'),
            locked: Boolean(NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked())
          };
        }""")
        check(opened["open"] and opened["focusedInSheet"] and opened["hasDialogName"] and opened["expanded"] == "true", "select: mobile sheet enters focus and exposes dialog name", str(opened))
        check(opened["locked"], "select: mobile sheet acquires shared scroll lock", str(opened))
        page.evaluate("""() => {
          const sheet = document.querySelector('.ngis-dd-sheet');
          const stops = [...sheet.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]):not([type="hidden"]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')].filter(el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
          stops[stops.length - 1].focus();
        }""")
        page.keyboard.press("Tab")
        wrapped = page.evaluate("""() => {
          const sheet = document.querySelector('.ngis-dd-sheet');
          const stops = [...sheet.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]):not([type="hidden"]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')].filter(el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
          return document.activeElement === stops[0];
        }""")
        check(wrapped, "select: Tab wraps within mobile sheet", str(wrapped))
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        closed = page.evaluate("""() => {
          const trigger = document.querySelector('#examSubjectFilter').closest('.ngis-dd').querySelector('.ngis-dd-trigger');
          return {
            open: NGISSelect.isOpen(), expanded: trigger.getAttribute('aria-expanded'),
            controls: trigger.hasAttribute('aria-controls'), activeDescendant: trigger.hasAttribute('aria-activedescendant'),
            focused: document.activeElement === trigger,
            locked: NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked()
          };
        }""")
        check(not closed["open"] and closed["expanded"] == "false" and not closed["controls"] and not closed["activeDescendant"], "select: close clears expanded and stale ARIA references", str(closed))
        check(closed["focused"] and not closed["locked"], "select: Escape restores trigger focus and releases scroll lock", str(closed))
    page.close()


def test_account_panels(browser):
    cases = [
        ("student", "/pages/student/student-exams.html"),
        ("teacher", "/pages/teacher/teacher-roster.html"),
        ("admin", "/pages/admin/admin.html"),
    ]
    for role, path in cases:
        page = browser.new_page(viewport={"width": 375, "height": 812})
        visit(page, role, path)
        trigger = page.locator("#ngisMobileProfileBtn")
        try:
            trigger.wait_for(state="visible", timeout=5000)
        except Exception:
            pass
        check(trigger.count() == 1 and trigger.is_visible(), f"{role}-account: mobile account trigger is available")
        if trigger.count() and trigger.is_visible():
            trigger.click()
            page.wait_for_timeout(80)
            opened = page.evaluate("""() => {
              const trigger = document.getElementById('ngisMobileProfileBtn');
              const panel = document.getElementById('ngisNavAccountPanel');
              return {
                open: Boolean(panel && panel.classList.contains('is-open')),
                hidden: panel && panel.getAttribute('aria-hidden'),
                role: panel && panel.getAttribute('role'),
                label: panel && panel.getAttribute('aria-label'),
                expanded: trigger && trigger.getAttribute('aria-expanded'),
                controls: trigger && trigger.getAttribute('aria-controls'),
                panelId: panel && panel.id,
                bounds: panel ? (() => { const r=panel.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight + 1 && r.left >= 0 && r.right <= innerWidth + 1; })() : false,
                locked: Boolean(NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked())
              };
            }""")
            check(opened["open"] and opened["hidden"] == "false" and opened["role"] == "region" and opened["label"] == "Account menu", f"{role}-account: panel is exposed as a named non-modal region", str(opened))
            check(opened["expanded"] == "true" and opened["controls"] == opened["panelId"], f"{role}-account: trigger ARIA relationship points to its panel", str(opened))
            check(opened["bounds"] and not opened["locked"], f"{role}-account: panel is in viewport without a modal scroll lock", str(opened))
            page.locator("#ngisNavLogoutBtn").focus()
            page.keyboard.press("Escape")
            page.wait_for_timeout(50)
            closed = page.evaluate("""() => ({
              closed: !document.getElementById('ngisNavAccountPanel').classList.contains('is-open'),
              hidden: document.getElementById('ngisNavAccountPanel').getAttribute('aria-hidden'),
              expanded: document.getElementById('ngisMobileProfileBtn').getAttribute('aria-expanded'),
              focused: document.activeElement === document.getElementById('ngisMobileProfileBtn'),
              locked: NGIS_SCROLL_LOCK && NGIS_SCROLL_LOCK.isLocked()
            })""")
            check(closed["closed"] and closed["hidden"] == "true" and closed["expanded"] == "false", f"{role}-account: Escape closes and clears panel state", str(closed))
            check(closed["focused"] and not closed["locked"], f"{role}-account: Escape restores focus without leaking a lock", str(closed))
        page.close()

    matrix = browser.new_page(viewport={"width": 320, "height": 812})
    visit(matrix, "student", "/pages/student/student-exams.html")
    for width in (320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920):
        matrix.set_viewport_size({"width": width, "height": 812})
        selector = "#ngisMobileProfileBtn" if width < 768 else "#ngisNavProfileChip"
        trigger = matrix.locator(selector)
        try:
            trigger.wait_for(state="visible", timeout=2500)
        except Exception:
            pass
        if not trigger.count() or not trigger.is_visible():
            check(False, f"account: trigger is visible at {width}px")
            continue
        trigger.click()
        matrix.wait_for_timeout(40)
        bounds = matrix.evaluate("""() => {
          const panel = document.getElementById('ngisNavAccountPanel');
          const r = panel.getBoundingClientRect();
          return panel.classList.contains('is-open') && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight;
        }""")
        check(bounds, f"account: panel stays in bounds at {width}px", str(bounds))
        matrix.keyboard.press("Escape")
        matrix.wait_for_timeout(30)
    matrix.close()

    short = browser.new_page(viewport={"width": 375, "height": 320})
    visit(short, "student", "/pages/student/student-exams.html")
    short.locator("#ngisMobileProfileBtn").wait_for(state="visible", timeout=5000)
    short.locator("#ngisMobileProfileBtn").click()
    short.wait_for_timeout(80)
    geometry = short.evaluate("""() => {
      const panel = document.getElementById('ngisNavAccountPanel');
      const logout = document.getElementById('ngisNavLogoutBtn');
      const r = panel.getBoundingClientRect();
      panel.scrollTop = panel.scrollHeight;
      const lr = logout.getBoundingClientRect();
      return {
        inBounds: r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth,
        scrollable: panel.scrollHeight > panel.clientHeight,
        scrollableStyle: getComputedStyle(panel).overflowY === 'auto',
        lastActionReachable: lr.top >= r.top && lr.bottom <= r.bottom + 1
      };
    }""")
    check(geometry["inBounds"] and geometry["scrollable"] and geometry["scrollableStyle"] and geometry["lastActionReachable"], "account: long panel remains reachable in a 375x320 viewport", str(geometry))
    short.keyboard.press("Escape")
    short.wait_for_timeout(50)
    short.close()


def main():
    global passed
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_native_sheet_lifecycle(browser)
            test_menu_respects_modal_focus_scope(browser)
            test_menu_short_landscape_and_mobile_sheet(browser)
            test_mobile_select_sheet_focus_and_restore(browser)
            test_account_panels(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
