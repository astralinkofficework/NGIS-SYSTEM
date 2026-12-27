from playwright.sync_api import sync_playwright

url = 'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student'
for name, w, h in [('dept-desktop', 1440, 1000), ('dept-mobile', 390, 844)]:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(url, wait_until='networkidle')
        pg.wait_for_timeout(1500)
        pg.screenshot(path=f'scratch/department-{name}.png', full_page=True)
        print(name, pg.title())
        b.close()