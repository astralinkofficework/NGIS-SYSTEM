def update_other_css():
    # 1. assets/css/app.css
    with open('assets/css/app.css', 'r', encoding='utf-8') as f:
        app_css = f.read()
    
    app_css = app_css.replace(
        "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');",
        "/* Google Fonts loaded via unified layout & preconnect */"
    )
    app_css = app_css.replace(
        "--font-heading: 'Inter', sans-serif;",
        "--font-heading: var(--font-primary, 'Plus Jakarta Sans', sans-serif);"
    )
    app_css = app_css.replace(
        "--font-body:    'Inter', sans-serif;",
        "--font-body:    var(--font-primary, 'Plus Jakarta Sans', sans-serif);"
    )
    app_css = app_css.replace(
        "--font-sans:    'Inter', sans-serif;",
        "--font-sans:    var(--font-primary, 'Plus Jakarta Sans', sans-serif);"
    )
    app_css = app_css.replace(
        '--sans: "Inter", system-ui, -apple-system, sans-serif;',
        '--sans: "Plus Jakarta Sans", "Inter", "Kantumruy Pro", system-ui, -apple-system, sans-serif;'
    )
    app_css = app_css.replace(
        "font-family: 'Inter', -apple-system, sans-serif !important;",
        "font-family: var(--font-primary) !important;"
    )
    app_css = app_css.replace(
        "font-family: 'Inter', -apple-system, sans-serif;",
        "font-family: var(--font-primary);"
    )
    app_css = app_css.replace(
        "font-family: 'Inter', sans-serif !important;",
        "font-family: var(--font-primary) !important;"
    )
    app_css = app_css.replace(
        "font-family: 'Inter', sans-serif;",
        "font-family: var(--font-primary);"
    )
    
    with open('assets/css/app.css', 'w', encoding='utf-8') as f:
        f.write(app_css)
    print("Updated assets/css/app.css")

    # 2. assets/css/hero.css
    with open('assets/css/hero.css', 'r', encoding='utf-8') as f:
        hero_css = f.read()
    hero_css = hero_css.replace(
        "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');",
        "/* Fonts loaded via unified layout.js */"
    )
    hero_css = hero_css.replace(
        "font-family: 'Inter', sans-serif !important;",
        "font-family: var(--font-primary) !important;"
    )
    hero_css = hero_css.replace(
        "'Inter', 'Noto Sans Khmer', 'Kantumruy Pro', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
        "var(--font-primary)"
    )
    with open('assets/css/hero.css', 'w', encoding='utf-8') as f:
        f.write(hero_css)
    print("Updated assets/css/hero.css")

    # 3. assets/css/navbar.css
    with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
        navbar_css = f.read()
    navbar_css = navbar_css.replace(
        "font-family: 'Inter', sans-serif !important;",
        "font-family: var(--font-primary) !important;"
    )
    navbar_css = navbar_css.replace(
        "font-family: 'Inter', -apple-system, sans-serif !important;",
        "font-family: var(--font-primary) !important;"
    )
    with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
        f.write(navbar_css)
    print("Updated assets/css/navbar.css")

    # 4. assets/css/shared-components.css
    with open('assets/css/shared-components.css', 'r', encoding='utf-8') as f:
        shared_css = f.read()
    shared_css = shared_css.replace(
        "font-family: 'Inter', sans-serif !important;",
        "font-family: var(--font-primary) !important;"
    )
    shared_css = shared_css.replace(
        "font-family: var(--token-font-family, 'Inter', sans-serif) !important;",
        "font-family: var(--font-primary) !important;"
    )
    with open('assets/css/shared-components.css', 'w', encoding='utf-8') as f:
        f.write(shared_css)
    print("Updated assets/css/shared-components.css")

    # 5. Remaining css files
    others = [
        ('assets/css/admin-operations-control.css', "font-family: 'Inter', sans-serif;", "font-family: var(--font-primary);"),
        ('assets/css/exams-simple.css', 'font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;', "font-family: var(--font-primary);"),
        ('assets/css/profiles.css', "font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;", "font-family: var(--font-primary);"),
        ('assets/css/roles-access.css', "font-family: var(--font-primary, 'Inter', system-ui, sans-serif);", "font-family: var(--font-primary);"),
        ('assets/css/school-information.css', "font-family: 'Inter', -apple-system, sans-serif;", "font-family: var(--font-primary);"),
        ('assets/css/bottom-nav.css', "font-family: var(--font-primary, 'Inter', -apple-system, BlinkMacSystemFont, sans-serif);", "font-family: var(--font-primary);")
    ]
    for path, old_s, new_s in others:
        with open(path, 'r', encoding='utf-8') as f:
            c = f.read()
        if old_s in c:
            c = c.replace(old_s, new_s)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(c)
            print(f"Updated {path}")

if __name__ == '__main__':
    update_other_css()
