import os
from playwright.sync_api import sync_playwright

FILES = [
    'student.html',
    'student-timetable.html',
    'student-services.html',
    'student-attendance.html',
    'student-grades.html',
    'student-assignments.html',
    'student-exams.html',
    'student-calendar.html',
    'student-announcements.html',
    'student-notifications.html',
    'student-profile.html',
    'student-lost-found.html'
]

def check_all():
    with sync_playwright() as p:
        b = p.chromium.launch()
        for f in FILES:
            page = b.new_page(viewport={"width": 1440, "height": 900})
            url = f"http://127.0.0.1:3000/pages/student/{f}"
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(300)
            res = page.evaluate("""() => {
                const hero = document.getElementById('heroBanner') || document.querySelector('.hero');
                const heroBody = hero ? hero.querySelector('.hero-body') : null;
                const heroStrip = hero ? hero.querySelector('.hero-strip') : null;
                const heroTitle = hero ? hero.querySelector('.hero-title')?.textContent.trim() : null;
                const heroGreeting = hero ? hero.querySelector('.hero-greeting')?.textContent.trim() : null;
                const heroHeight = hero ? hero.getBoundingClientRect().height : null;
                return {
                    hasHero: !!hero,
                    hasHeroBody: !!heroBody,
                    hasHeroStrip: !!heroStrip,
                    heroTitle,
                    heroGreeting,
                    heroHeight
                };
            }""")
            print(f"{f}: {res}")
            page.close()
        b.close()

if __name__ == '__main__':
    check_all()
