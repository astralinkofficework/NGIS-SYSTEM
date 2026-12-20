"""Live account-settings permission, navigation, and responsive regressions.

Run with the NGIS server available at NGIS_BASE_URL (default port 3000).
The probe uses demo bearer identities and never submits profile/password/photo
mutations; profile edits are intentionally discarded after dirty-guard checks.
"""
import json
import os
import sys
from urllib.parse import parse_qs, urlparse
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright
from browser_support import launch_browser

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
STUDENT_URL = BASE + "/pages/student/student-profile.html?account-qa=student"
TEACHER_URL = BASE + "/pages/teacher/teacher-profile.html?account-qa=teacher"
VIEWPORTS = [
    (320, 640), (375, 812), (390, 844), (430, 932), (640, 800),
    (768, 1024), (1024, 768), (1280, 800), (1440, 900), (1920, 1080),
    (844, 390),
]

STUDENT_INIT = """
localStorage.setItem('ngis_token', 'mock-jwt-token-student');
localStorage.setItem('ngis_user', JSON.stringify({id:'STU-QA',name:'Account QA Student',role:'student'}));
localStorage.setItem('ngis_role', 'student');
localStorage.setItem('ngis_active_portal', 'student');
localStorage.setItem('ngis_demo_mode', '0');
"""
TEACHER_INIT = """
localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
localStorage.setItem('ngis_user', JSON.stringify({id:'TCH-QA',name:'Account QA Teacher',role:'teacher'}));
localStorage.setItem('ngis_role', 'teacher');
localStorage.setItem('ngis_active_portal', 'teacher');
localStorage.setItem('ngis_demo_mode', '0');
"""

results = []


def check(name, condition, detail=""):
    passed = bool(condition)
    results.append((name, passed))
    print(("PASS " if passed else "FAIL ") + name + (" — " + str(detail) if detail else ""))


def load_profile(browser, role, viewport=(375, 812)):
    context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]}, service_workers="block")
    context.add_init_script(STUDENT_INIT if role == "student" else TEACHER_INIT)
    page = context.new_page()
    page.goto(STUDENT_URL if role == "student" else TEACHER_URL, wait_until="networkidle", timeout=30000)
    page.wait_for_function("() => !!(window.NGIS_ACCOUNT_SETTINGS && window.NGIS_ACCOUNT_SETTINGS.state.data)", timeout=12000)
    return context, page


def unavailable_host(page):
    return page.evaluate("""() => {
      const host = document.querySelector('[data-ngis-student-classes-strict="true"]');
      return host ? {unavailable:host.classList.contains('ngis-sc--unavailable'), text:host.innerText} : null;
    }""")


def check_viewports(page, role):
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(70)
        metrics = page.evaluate("""() => {
          const list=document.querySelector('.ac-mobile-list');
          const tabs=document.querySelector('#accountSettingsRoot [role="tablist"]');
          const panel=document.querySelector('#accountSettingsRoot [role="tabpanel"]');
          return {
            width:innerWidth,
            overflow:document.documentElement.scrollWidth > innerWidth || document.body.scrollWidth > innerWidth,
            mobileList:!!list && getComputedStyle(list).display !== 'none',
            tabs:!!tabs && getComputedStyle(tabs).display !== 'none',
            tabCount:tabs ? tabs.querySelectorAll('[role="tab"]').length : 0,
            panelVisible:!!panel && getComputedStyle(panel).display !== 'none',
            hamburger:!!document.querySelector('[data-action="toggle-sidebar"]') && getComputedStyle(document.querySelector('[data-action="toggle-sidebar"]')).display !== 'none'
          };
        }""")
        check(f"{role} viewport {width}x{height}: no horizontal overflow", not metrics["overflow"], metrics)
        if role == "student":
            check(f"student viewport {width}x{height}: exactly two profile tabs and visible panel",
                  metrics["tabCount"] == 2 and metrics["tabs"] and metrics["panelVisible"] and not metrics["mobileList"], metrics)
        else:
            check(f"teacher viewport {width}x{height}: Personal panel inline with no section tabs or list",
                  metrics["panelVisible"] and not metrics["tabs"] and not metrics["mobileList"], metrics)
        if width <= 640:
            check(f"{role} viewport {width}x{height}: mobile hamburger visible", metrics["hamburger"], metrics)


def run_student(browser):
    context, page = load_profile(browser, "student")
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    data = page.evaluate("""() => {
      const d=window.NGIS_ACCOUNT_SETTINGS.state.data;
      return {role:d.role, editable:d.editableFields, photo:d.canChangePhoto, security:d.security,
        editVisible:!!document.querySelector('[data-action="edit-profile"]'),
        photoVisible:!!document.querySelector('[data-action="change-photo"]')};
    }""")
    check("student account loads server capabilities", data["role"] == "student" and set(data["editable"]) == {"phone", "address", "dob", "gender"} and data["photo"], data)
    check("student profile exposes authorized Change Photo", data["photoVisible"], data)
    check("student account omits unsupported 2FA", not data["security"].get("twoFactorAvailable") and "Two-Factor Authentication" not in page.locator("body").inner_text())
    page.wait_for_function("() => document.querySelector('.ngis-profile-name')?.textContent.trim() === 'Nrinphouneta Hok'", timeout=12000)
    navbar_name = page.locator('.ngis-profile-name').inner_text().strip()
    navbar_avatar = page.locator('.ngis-profile-avatar').get_attribute('src')
    canonical_avatar = page.evaluate("() => window.NGIS_ACCOUNT_SETTINGS.state.data.avatarUrl")
    check("global navbar identity matches authenticated Student profile", navbar_name == "Nrinphouneta Hok" and "Account QA Student" not in page.locator('#ngisNavAccountPanel').inner_text(), navbar_name)
    check("global navbar photo uses the authenticated profile photo", navbar_avatar.endswith(canonical_avatar), navbar_avatar)
    check("Student profile exposes exactly Personal Information and Activity Logs",
          page.locator('#accountSettingsRoot [role="tab"]').all_inner_texts() == ["Personal Information", "Activity Logs"])

    # Activity history is loaded only for the authenticated self scope. Inject
    # safe test records to verify rendering, pagination, refresh and recovery.
    activity_fixture = {"fail_next": False, "offsets": []}
    def activity_route(route):
        query = parse_qs(urlparse(route.request.url).query)
        offset = int(query.get("offset", ["0"])[0])
        activity_fixture["offsets"].append(offset)
        if activity_fixture["fail_next"]:
            activity_fixture["fail_next"] = False
            route.fulfill(status=503, content_type="application/json", body='{"success":false,"error":"QA unavailable"}')
            return
        item = {
            "id": 1 if offset == 0 else 2,
            "action": "PROFILE_INFO_UPDATED",
            "title": '<img src=x onerror="window.__activityXss=1">Activity & update' if offset == 0 else "Older activity",
            "details": "<script>window.__activityDetailXss=1</script>Private-safe details" if offset == 0 else "Older safe details",
            "icon": "edit",
            "timestamp": "2026-12-20T10:00:00" if offset == 0 else "2026-12-19T09:00:00",
            "date": "2026-12-20" if offset == 0 else "2026-12-19",
            "time": "10:00" if offset == 0 else "09:00"
        }
        route.fulfill(json={"success": True, "total": 2, "offset": offset, "limit": 10, "logs": [item]})
    page.route("**/api/student/profile/activity-logs*", activity_route)
    page.locator('[role="tab"][data-section="activity"]').click()
    page.wait_for_function("() => { const a=window.NGIS_ACCOUNT_SETTINGS.state.activity; return a.loaded && !a.loading; }", timeout=8000)
    title = page.locator('#acPanel .ac-activity-title').first.inner_text()
    date_label = page.locator('#acPanel .ac-activity-date').first.inner_text()
    check("Activity Logs safely escape API text and format date groups",
          "<img" in title and page.locator('#acPanel .ac-activity-title img').count() == 0 and
          date_label != "2026-12-20" and page.evaluate("() => !window.__activityXss && !window.__activityDetailXss"),
          {"title": title, "date": date_label})
    page.locator('[data-action="load-more-activity"]').click()
    page.wait_for_function("() => { const a=window.NGIS_ACCOUNT_SETTINGS.state.activity; return !a.loading && a.items.length === 2; }", timeout=8000)
    check("Activity pagination appends older unique records", page.locator('#acPanel .ac-activity-item').count() == 2 and activity_fixture["offsets"][-1] == 1, activity_fixture["offsets"])
    activity_fixture["fail_next"] = True
    page.locator('[data-action="refresh-activity"]').click()
    page.wait_for_function("() => { const a=window.NGIS_ACCOUNT_SETTINGS.state.activity; return !a.loading && !!a.error; }", timeout=8000)
    check("Activity refresh failure preserves existing timeline records",
          page.evaluate("() => window.NGIS_ACCOUNT_SETTINGS.state.activity.items.length") == 2 and
          page.locator('.ac-activity-error').count() == 1)
    page.locator('[data-action="retry-activity"]').click()
    page.wait_for_function("() => { const a=window.NGIS_ACCOUNT_SETTINGS.state.activity; return !a.loading && !a.error; }", timeout=8000)
    check("Activity retry recovers after API failure", page.locator('#acPanel .ac-activity-item').count() == 1)
    page.locator('[role="tab"][data-section="personal"]').focus()
    page.keyboard.press("ArrowRight")
    page.wait_for_function("() => document.querySelector('[role=tab][data-section=activity]')?.getAttribute('aria-selected') === 'true'")
    keyboard_next = page.locator('[role="tab"][data-section="activity"]').evaluate("el => document.activeElement === el")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("() => document.querySelector('[role=tab][data-section=personal]')?.getAttribute('aria-selected') === 'true'")
    check("Student profile tabs support arrow-key navigation and focus", keyboard_next and page.locator('[role="tab"][data-section="personal"]').evaluate("el => document.activeElement === el"))

    # Force a class endpoint failure before a fresh account render; strict hosts
    # must show unavailable data instead of the generic demo enrollment.
    page.route("**/api/student-classes*", lambda route: route.fulfill(
        status=503, content_type="application/json", body='{"success":false,"error":"QA unavailable"}'
    ))
    page.reload(wait_until="networkidle")
    page.wait_for_function("() => document.querySelector('[data-ngis-student-classes-strict=\"true\"]')?.classList.contains('ngis-sc--unavailable')", timeout=10000)
    host = unavailable_host(page)
    check("strict Main Class host fails closed on 503", host and host["unavailable"] and "Grade 10A" not in host["text"], host)

    # A successful but incomplete response is also not permission to invent a
    # Main Class for the signed-in account.
    page.unroute("**/api/student-classes*")
    page.route("**/api/student-classes*", lambda route: route.fulfill(
        status=200, content_type="application/json", body='{"success":true,"data":{}}'
    ))
    page.evaluate("window.NGISStudentClasses.refresh()")
    page.wait_for_function("() => document.querySelector('[data-ngis-student-classes-strict=\"true\"]')?.classList.contains('ngis-sc--unavailable')", timeout=10000)
    host = unavailable_host(page)
    check("strict Main Class host fails closed when self is absent", host and host["unavailable"] and "Grade 10A" not in host["text"], host)
    page.unroute("**/api/student-classes*")

    # Simulate an avatar save failure without mutating the demo account. The
    # preview and retry action must remain available until the user cancels.
    original_avatar = page.evaluate("() => window.NGIS_ACCOUNT_SETTINGS.state.data.avatarUrl")
    page.route("**/api/account/avatar*", lambda route: route.fulfill(
        status=503, content_type="application/json", body='{"success":false,"error":"QA unavailable"}'
    ))
    photo_bytes = BytesIO()
    Image.new("RGB", (2, 2), (40, 90, 130)).save(photo_bytes, format="PNG")
    page.locator("#acPhotoInput").set_input_files({
        "name": "account-qa.png",
        "mimeType": "image/png",
        "buffer": photo_bytes.getvalue(),
    })
    photo_panel = page.locator(".ngis-sheet-backdrop--fullscreen .ngis-sheet-panel--fullscreen")
    photo_panel.wait_for(state="visible")
    photo_panel.locator('[data-action="save"]').click()
    page.wait_for_function("() => { const button=document.querySelector('.ngis-sheet-panel--fullscreen [data-action=save]'); return button && !button.disabled; }", timeout=5000)
    check("student avatar upload failure retains preview and retry action",
          photo_panel.is_visible() and photo_panel.locator(".ac-photo-preview").count() == 1 and
          photo_panel.locator('[data-action="save"]').inner_text() == "Save Photo")
    check("student avatar upload failure does not replace the current photo",
          page.evaluate("() => window.NGIS_ACCOUNT_SETTINGS.state.data.avatarUrl") == original_avatar)
    page.wait_for_function("() => document.querySelector('.ngis-upload-feedback .ngis-upload-actions button')?.textContent === 'Return to Form'", timeout=5000)
    feedback_actions = page.locator('.ngis-upload-feedback .ngis-upload-actions button')
    feedback_labels = feedback_actions.all_inner_texts()
    check("student photo upload error offers Return to Form",
          "Return to Form" in feedback_labels, feedback_labels)
    page.get_by_role("button", name="Return to Form").click()
    page.wait_for_function("() => !document.querySelector('.ngis-upload-feedback')", timeout=5000)
    photo_panel.locator('[data-action="cancel"]').click()
    page.wait_for_timeout(320)
    page.unroute("**/api/account/avatar*")

    # Restored Activity Logs state must fetch on direct entry, not only after a tab click.
    page.goto(STUDENT_URL + "&section=activity", wait_until="networkidle")
    page.wait_for_function("() => { const a=window.NGIS_ACCOUNT_SETTINGS?.state.activity; return a && a.loaded && !a.loading; }", timeout=8000)
    check("direct Activity Logs URL restores and loads its section",
          page.locator('[role="tab"][data-section="activity"]').get_attribute("aria-selected") == "true" and
          page.locator('#acPanel .ac-activity-item').count() == 1)

    # Student tabs remain in-page on mobile; authorized editing uses one full-view.
    page.set_viewport_size({"width": 375, "height": 812})
    page.locator('[role="tab"][data-section="personal"]').click()
    edit_trigger = page.locator('#accountSettingsRoot [data-action="edit-profile"]')
    edit_trigger.click()
    panel = page.locator('.ngis-sheet-backdrop--fullscreen .ngis-sheet-panel--fullscreen')
    panel.wait_for(state="visible")
    panel_height = panel.evaluate("el => el.getBoundingClientRect().height")
    check("student mobile Edit Profile full-view fills dynamic viewport", abs(panel_height - 812) <= 1, panel_height)
    form = panel.locator("#acEditForm")
    form.wait_for(state="visible")
    phone = form.locator('[name="phone"]')
    phone.fill("555-ACCOUNT-QA")
    page.once("dialog", lambda dialog: dialog.dismiss())
    panel.locator(".ngis-sheet-back").click()
    retained = panel.locator('[name="phone"]').input_value()
    check("student dirty Back rejection preserves form values", retained == "555-ACCOUNT-QA" and panel.locator(".ngis-sheet-title").inner_text() == "Edit Profile", retained)
    page.once("dialog", lambda dialog: dialog.accept())
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)
    check("student Escape closes editor and restores launcher focus",
          page.locator(".ngis-sheet-backdrop--fullscreen").count() == 0 and edit_trigger.evaluate("el => document.activeElement === el"))
    check("student overlay releases shared scroll lock", not page.locator("body").evaluate("el => el.classList.contains('ngis-sheet-open') || el.classList.contains('ngis-modal-open')"))

    for width, height in [(320, 640), (430, 932), (640, 360)]:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(80)
        page.locator('[role="tab"][data-section="personal"]').click()
        page.locator('#accountSettingsRoot [data-action="edit-profile"]').click()
        geometry_panel = page.locator('.ngis-sheet-backdrop--fullscreen .ngis-sheet-panel--fullscreen')
        geometry_panel.wait_for(state="visible")
        measured = geometry_panel.evaluate("el => el.getBoundingClientRect().height")
        check(f"student full-view geometry {width}x{height}", abs(measured - height) <= 1, measured)
        input_font = geometry_panel.locator('#acEdit-phone').evaluate("el => parseFloat(getComputedStyle(el).fontSize)")
        check(f"student mobile input avoids browser zoom at {width}px", input_font >= 16, input_font)
        geometry_panel.locator('[data-action="cancel"]').click()
        page.wait_for_timeout(300)

    check_viewports(page, "student")
    check("student profile has no uncaught browser exceptions", not page_errors, page_errors)
    context.close()


def run_expired_student_session(browser):
    context, page = load_profile(browser, "student", viewport=(1280, 800))
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.wait_for_function("() => document.querySelector('.ngis-profile-name')?.textContent.trim() === 'Nrinphouneta Hok'", timeout=12000)
    old_avatar = page.locator('.ngis-profile-avatar').get_attribute('src')
    page.locator('#ngisNavProfileChip').click()
    panel = page.locator('#ngisNavAccountPanel')
    page.wait_for_function("() => document.querySelector('#ngisNavAccountPanel')?.getAttribute('aria-hidden') === 'false'", timeout=5000)

    session = {"expired": False}
    def auth_route(route):
        if session["expired"]:
            route.fulfill(status=401, content_type="application/json", body='{"success":false,"error":"Session expired"}')
        else:
            route.continue_()
    page.route("**/api/auth/me*", auth_route)
    session["expired"] = True
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_function("""() => {
      const state=window.NGIS_ACCOUNT_SETTINGS?.state;
      const chip=document.querySelector('#ngisNavProfileChip');
      const error=document.querySelector('#accountSettingsRoot [data-account-error="true"]');
      return state && state.data === null && error && chip?.disabled &&
        document.querySelector('.ngis-profile-name')?.textContent.trim() === 'Account unavailable' &&
        document.querySelector('#ngisNavAccountPanel')?.getAttribute('aria-hidden') === 'true';
    }""", timeout=8000)
    after_expiry = page.evaluate("""() => ({
      name:document.querySelector('.ngis-profile-name')?.textContent.trim(),
      accountName:document.querySelector('#ngisNavAccountPanel .ngis-account-header-name')?.textContent.trim(),
      chipDisabled:document.querySelector('#ngisNavProfileChip')?.disabled,
      mobileDisabled:document.querySelector('#ngisMobileProfileBtn')?.disabled,
      panelHidden:document.querySelector('#ngisNavAccountPanel')?.getAttribute('aria-hidden') === 'true',
      avatar:document.querySelector('.ngis-profile-avatar')?.getAttribute('src'),
      dataCleared:window.NGIS_ACCOUNT_SETTINGS.state.data === null,
      profileActions:document.querySelectorAll('#accountSettingsRoot [data-action="edit-profile"], #accountSettingsRoot [data-action="change-photo"]').length,
      errorText:document.querySelector('#accountSettingsRoot [data-account-error="true"]')?.innerText || ''
    })""")
    check("expired identity clears navbar name/photo and closes the account menu",
          after_expiry["name"] == "Account unavailable" and after_expiry["accountName"] == "Account unavailable" and
          after_expiry["panelHidden"] and after_expiry["avatar"] != old_avatar, after_expiry)
    check("expired identity clears private profile data and edit/photo controls",
          after_expiry["dataCleared"] and after_expiry["profileActions"] == 0 and
          "Sign in again" in after_expiry["errorText"], after_expiry)
    check("expired identity disables desktop and mobile account actions",
          after_expiry["chipDisabled"] and after_expiry["mobileDisabled"] and
          page.locator('#accountSettingsRoot [data-action="retry"]').count() == 1)

    page.set_viewport_size({"width": 390, "height": 844})
    check("expired account remains unavailable at mobile width",
          page.locator('#ngisMobileProfileBtn').is_disabled() and
          page.locator('#ngisNavAccountPanel').get_attribute('aria-hidden') == 'true' and
          page.evaluate("() => window.NGIS_ACCOUNT_SETTINGS.state.data === null"))

    session["expired"] = False
    page.locator('#accountSettingsRoot [data-action="retry"]').click()
    page.wait_for_function("""() => document.querySelector('.ngis-profile-name')?.textContent.trim() === 'Nrinphouneta Hok' &&
      window.NGIS_ACCOUNT_SETTINGS?.state.data && !document.querySelector('#accountSettingsRoot [data-account-error="true"]')
    """, timeout=12000)
    check("identity re-verification restores profile after session recovery",
          page.locator('#ngisNavProfileChip').is_enabled() and
          page.locator('#accountSettingsRoot .ac-name').inner_text().strip() == "Nrinphouneta Hok")

    page.locator('#accountSettingsRoot [data-action="edit-profile"]').click()
    editor = page.locator('.ngis-sheet-backdrop--fullscreen .ngis-sheet-panel--account-full')
    editor.wait_for(state="visible")
    page.evaluate("window.dispatchEvent(new CustomEvent('ngis:session-expired', {detail:{role:'student'}}))")
    page.wait_for_function("() => window.NGIS_ACCOUNT_SETTINGS.state.data === null && !document.querySelector('.ngis-sheet-backdrop.is-open .ngis-sheet-panel--account, .ngis-sheet-backdrop.is-open .ngis-sheet-panel--account-full')", timeout=5000)
    check("session expiration force-closes the active account editor",
          page.locator('.ngis-sheet-backdrop.is-open .ngis-sheet-panel--account, .ngis-sheet-backdrop.is-open .ngis-sheet-panel--account-full').count() == 0 and
          page.evaluate("() => window.NGIS_ACCOUNT_SETTINGS.state.data === null"))
    session["expired"] = False
    page.locator('#accountSettingsRoot [data-action="retry"]').click()
    page.wait_for_function("() => document.querySelector('.ngis-profile-name')?.textContent.trim() === 'Nrinphouneta Hok' && window.NGIS_ACCOUNT_SETTINGS?.state.data", timeout=12000)
    check("profile recovers after re-verification from an open-editor expiry",
          page.locator('#accountSettingsRoot .ac-name').inner_text().strip() == "Nrinphouneta Hok")
    check("session-expiration flow has no uncaught browser exceptions", not page_errors, page_errors)
    context.close()


def run_teacher(browser):
    context, page = load_profile(browser, "teacher")
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    data = page.evaluate("""() => {
      const d=window.NGIS_ACCOUNT_SETTINGS.state.data;
      return {role:d.role, editable:d.editableFields, photo:d.canChangePhoto,
        security:d.security, actions:[...document.querySelectorAll('#accountSettingsRoot [data-action]')].map(x=>x.dataset.action)};
    }""")
    check("teacher official profile is read-only by API capability", data["role"] == "teacher" and data["editable"] == [] and data["photo"] is False, data)
    check("teacher profile hides Edit Profile and Change Photo", "edit-profile" not in data["actions"] and "change-photo" not in data["actions"], data["actions"])
    check("teacher security shows only supported password option", data["security"].get("changePasswordAvailable") and not data["security"].get("twoFactorAvailable"), data["security"])

    # The teacher profile is Personal-only: no Security or Preferences sections.
    check("teacher profile exposes only the Personal section",
          page.locator('#accountSettingsRoot [role="tab"]').count() == 0 and
          page.locator('#accountSettingsRoot .ac-mobile-list').count() == 0 and
          page.locator('#accountSettingsRoot .ac-panel-title').first.inner_text().strip() == "Personal Information")
    root_text = page.locator('#accountSettingsRoot').inner_text()
    check("teacher profile omits Security and Preferences copy",
          "Security" not in root_text and "Preferences" not in root_text)

    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(150)
    mobile_panel = page.locator('#accountSettingsRoot [role="tabpanel"]')
    check("teacher mobile renders the Personal panel inline (no settings list)",
          mobile_panel.is_visible() and page.locator('#accountSettingsRoot .ac-mobile-list').count() == 0 and
          "Edit Profile" not in page.locator('#accountSettingsRoot').inner_text())

    check_viewports(page, "teacher")
    check("teacher profile has no uncaught browser exceptions", not page_errors, page_errors)
    context.close()


def run():
    with sync_playwright() as runtime:
        browser = launch_browser(runtime)
        try:
            run_student(browser)
            run_expired_student_session(browser)
            run_teacher(browser)
        finally:
            browser.close()
    passed = sum(1 for _, ok in results if ok)
    failed = len(results) - passed
    print(f"\n{passed}/{len(results)} checks passed; {failed} failed")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
