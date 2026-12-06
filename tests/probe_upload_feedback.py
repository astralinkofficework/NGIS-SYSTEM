"""Rendered frontend design demo checks. No actual upload requests."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import launch_browser

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'scratch/upload-feedback-browser'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    checks=[]
    with sync_playwright() as runtime:
        browser=launch_browser(runtime)
        try:
            for width in [320,375,390,430,768,1024,1280,1440,1920]:
                page=browser.new_page(viewport={'width':width,'height':844})
                page.goto('http://127.0.0.1:8933/docs/ui-previews/upload-feedback.html',wait_until='domcontentloaded')
                page.wait_for_function('!!window.NGIS_UPLOAD_DESIGN')
                page.locator('[data-demo=unknown]').click()
                popup=page.locator('.uf-design-overlay')
                page.wait_for_function('document.querySelector(".uf-design-overlay .uf-design-card").dataset.state === "uploading"')
                current=page.locator('.uf-design-overlay .uf-design-card')
                assert current.get_attribute('data-state')=='uploading'
                assert page.locator('.uf-design-overlay [role=progressbar]').get_attribute('aria-valuenow') is None
                box=current.bounding_box()
                assert box['x']>=15 and box['x']+box['width']<=width-15
                assert box['width']<=400
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                if width in [390,1440]:page.screenshot(path=str(OUT/f'uploading-{width}.png'))
                page.get_by_role('button',name='Cancel Preview',exact=True).click()
                page.wait_for_selector('.uf-design-overlay',state='detached')
                assert popup.count()==0
                page.locator('[data-demo=error]').click()
                page.wait_for_selector('.uf-design-overlay .uf-design-card[data-state=error]',timeout=12000)
                if width in [390,1440]:page.screenshot(path=str(OUT/f'error-{width}.png'))
                page.get_by_role('button',name='Try Again',exact=True).click()
                page.wait_for_selector('.uf-design-overlay .uf-design-card[data-state=success]',timeout=12000)
                if width in [390,1440]:page.screenshot(path=str(OUT/f'success-{width}.png'))
                page.wait_for_selector('.uf-design-overlay',state='detached')
                assert not page.evaluate('document.body.classList.contains("ngis-modal-open")')
                checks.append({'width':width,'status':'passed'})
                page.close()
        finally:browser.close()
    (OUT/'results.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print(f'{len(checks)} upload feedback viewports passed; mocked frontend demonstration only.')


if __name__=='__main__':main()
