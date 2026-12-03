"""Shared browser launch configuration; no changes to sandbox/security flags."""
import os
from pathlib import Path


def launch_browser(playwright):
    options = {'timeout': 10000}
    selected = os.environ.get('NGIS_QA_BROWSER')
    if selected:
        executable = Path(selected).expanduser().resolve()
        if not executable.is_file():
            raise FileNotFoundError('Selected QA browser executable does not exist.')
        options['executable_path'] = str(executable)
    return playwright.chromium.launch(**options)


if __name__ == '__main__':
    from playwright.sync_api import sync_playwright
    with sync_playwright() as runtime:
        browser = launch_browser(runtime)
        try:
            page = browser.new_page()
            page.set_content('<main><h1>NGIS browser preflight</h1></main>')
            assert page.locator('h1').inner_text() == 'NGIS browser preflight'
            print('PASS Browser rendered the preflight page.')
        finally:
            browser.close()
