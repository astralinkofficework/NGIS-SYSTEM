"""Browser regression probe using real Flask multipart/storage in a temporary fixture.

No running server or production data needed. Requires an executable Playwright browser.
This tests web layout, not the native iOS status bar.
"""
from pathlib import Path
import sys
from flask import send_from_directory
from playwright.sync_api import sync_playwright
from test_learning_materials_api import LearningMaterialsTests
from browser_support import launch_browser

ROOT = Path(__file__).resolve().parents[1]
checks = 0


def check(ok, label):
    global checks
    assert ok, label
    checks += 1
    print('PASS ' + label)


def main():
    fixture = LearningMaterialsTests()
    fixture.setUp()
    fixture.app.add_url_rule('/<path:name>', 'fixture_static', lambda name: send_from_directory(ROOT, name))
    # Use the actual lesson API/storage; optional unrelated shell APIs may be unavailable.
    def route_request(route):
        req = route.request
        from urllib.parse import urlsplit
        target = urlsplit(req.url)
        headers = dict(req.headers)
        headers['X-Test-User'] = 'teacher'
        response = fixture.client.open(target.path + ('?' + target.query if target.query else ''),
                                       method=req.method, headers=headers, data=req.post_data_buffer)
        try:
            route.fulfill(status=response.status_code, headers=dict(response.headers), body=response.get_data())
        finally:
            response.close()
    try:
        with sync_playwright() as p:
            browser = launch_browser(p)
            context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
            context.route('http://ngis.test/**', route_request)
            pg = context.new_page()
            errors = []
            pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.goto('http://ngis.test/pages/teacher/teacher-lessons.html', wait_until='domcontentloaded')
            pg.wait_for_function("document.getElementById('openUploadBtn') && !document.getElementById('openUploadBtn').disabled")
            pg.click('#openUploadBtn')
            pg.locator('#uploadModal').wait_for(state='visible')
            pg.fill('#inputLessonTitle', 'Responsive Lesson')
            pg.select_option('#selectClassId', 'a')
            pg.select_option('#selectSubjectId', 'Math')
            pg.locator('#lessonFileInput').set_input_files([
                {'name':'one.pdf', 'mimeType':'application/pdf', 'buffer':b'%PDF-1.4\n lesson one'},
                {'name':'two.pdf', 'mimeType':'application/pdf', 'buffer':b'%PDF-1.4\n lesson two'},
            ])
            pg.wait_for_function("document.querySelectorAll('.file-card').length === 2")
            check(pg.locator('#dropzoneWrap').evaluate("e=>e.classList.contains('is-collapsed')"), 'Dropzone collapses after real file selection')
            check(pg.locator('#addFilesBtn').is_visible(), 'Compact Add Files remains available')
            pg.click('button[form=uploadLessonForm]')
            pg.locator('#uploadModal').wait_for(state='hidden')
            check(len(fixture.db['lessons'][0]['files']) == 2, 'Create stores both uploaded file payloads')
            check(pg.locator('#lessonsTbody [data-edit]').count() == 1 and pg.locator('#lessonsTbody [data-delete]').count() == 1, 'Teacher row exposes only Edit and Delete')
            pg.click('#lessonsTbody [data-edit]')
            pg.locator('#uploadModal').wait_for(state='visible')
            check(pg.locator('.file-card').count() == 2, 'Editing restores every attachment')
            pg.fill('#inputLessonTitle', 'Edited Responsive Lesson')
            pg.click('button[form=uploadLessonForm]')
            pg.locator('#uploadModal').wait_for(state='hidden')
            check(fixture.db['lessons'][0]['title'] == 'Edited Responsive Lesson', 'Editing persists title on the backend')
            pg.fill('#lessonSearch', 'no matching title')
            check(pg.locator('#lessonsTbody [data-edit]').count() == 0, 'Search filters real lessons')
            pg.click('#lessonSearchClear')
            check(pg.locator('#lessonsTbody [data-edit]').count() == 1, 'Search clear restores the lesson')
            pg.select_option('#formatFilter', 'video')
            check(pg.locator('#lessonsTbody [data-edit]').count() == 0, 'File type filter applies')
            pg.click('#resetFilters')
            for width in (320, 390, 768, 1440):
                pg.set_viewport_size({'width': width, 'height': 844})
                pg.wait_for_timeout(300)
                check(pg.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), f'No page overflow at {width}px')
                check(pg.locator('#lessonsTbody tr[data-lesson-id]').first.is_visible(), f'Table row stays the record view at {width}px')
                check(pg.locator('#materialCards').count() == 0, f'No card fallback replaces table rows at {width}px')
                pg.evaluate('openUploadModal()')
                pg.wait_for_timeout(300)
                geo = pg.locator('.lesson-upload-panel').bounding_box()
                check(geo['x'] >= -1 and geo['x'] + geo['width'] <= width + 1, f'Popup fits at {width}px')
                if width <= 640:
                    check(abs(geo['height'] - 844) <= 2 and abs(geo['y']) <= 1, f'Full-screen form at {width}px')
                    check(pg.locator('#ngisChipDock').count() == 0 or not pg.locator('#ngisChipDock').is_visible(), 'Bottom dock hidden under form')
                pg.fill('#inputLessonTitle', 'Scrolling checks')
                pg.locator('#uploadLessonForm').evaluate('e=>e.scrollTop=e.scrollHeight')
                check(pg.locator('button[form=uploadLessonForm]').is_visible(), 'Action footer stays accessible')
                pg.keyboard.press('Escape')
                pg.locator('#uploadModal').wait_for(state='hidden')
                check(pg.evaluate("!document.body.classList.contains('ngis-modal-open')"), 'Close releases background lock')
            pg.evaluate("NGIS_UX.confirm = async () => true")
            pg.click('#lessonsTbody [data-delete]')
            pg.wait_for_function("document.querySelectorAll('#lessonsTbody [data-edit]').length === 0")
            check(not fixture.db['lessons'], 'Confirmed delete removes the backend record')
            check(not errors, 'No uncaught page errors: ' + str(errors))
            browser.close()
            print(f'{checks} browser checks passed. Native iOS indicators NOT tested.')
    finally:
        fixture.tearDown()


if __name__ == '__main__':
    main()
