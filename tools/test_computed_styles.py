from playwright.sync_api import sync_playwright

def test_styles():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html')
        page.wait_for_timeout(1000)
        
        stat_val = page.query_selector('.stat-val')
        print('Stat Val:', stat_val.inner_text() if stat_val else None)
        ff = page.evaluate('(el) => window.getComputedStyle(el).fontFamily', stat_val)
        print('Computed font-family for .stat-val:', ff)
        
        body = page.query_selector('body')
        print('Computed font-family for body:', page.evaluate('(el) => window.getComputedStyle(el).fontFamily', body))
        
        h1 = page.query_selector('h1, .page-title')
        print('Computed font-family for h1:', page.evaluate('(el) => window.getComputedStyle(el).fontFamily', h1))
        
        khmer = page.query_selector('.font-khmer, [lang="km"], .ks-h1, .khmer-text')
        if khmer:
            print('Khmer text element:', khmer.inner_text()[:30])
            print('Computed font-family for Khmer:', page.evaluate('(el) => window.getComputedStyle(el).fontFamily', khmer))
        
        # Check student grades
        page.goto('http://127.0.0.1:3000/pages/student/student-grades.html')
        page.wait_for_timeout(1000)
        grade_stat = page.query_selector('.stat-val, .stat-value, .kpi-value')
        print('\nStudent Grades Stat Val:', grade_stat.inner_text() if grade_stat else None)
        if grade_stat:
            print('Computed font-family for Grade Stat:', page.evaluate('(el) => window.getComputedStyle(el).fontFamily', grade_stat))
        
        # Check table
        tbl_td = page.query_selector('td')
        if tbl_td:
            print('Table td font-family:', page.evaluate('(el) => window.getComputedStyle(el).fontFamily', tbl_td))
            
        browser.close()

if __name__ == '__main__':
    test_styles()
