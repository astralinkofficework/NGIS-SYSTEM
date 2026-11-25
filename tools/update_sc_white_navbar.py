with open('assets/css/shared-components.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """.ngis-navbar {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  border-bottom: none !important;
  box-shadow: none !important;
}

html[data-theme="dark"] .ngis-navbar {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  border-bottom: none !important;
  box-shadow: none !important;
}"""

replacement = """.ngis-navbar {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  border: none !important;
  border-bottom: 1px solid #E1E9E3 !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.04) !important;
}

html[data-theme="dark"] .ngis-navbar {
  background: #18241E !important;
  background-color: #18241E !important;
  border: none !important;
  border-bottom: 1px solid #29352E !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.25) !important;
}"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/shared-components.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated shared-components.css navbar to white!")
else:
    c_n = content.replace('\r\n', '\n')
    t_n = target.replace('\r\n', '\n')
    if t_n in c_n:
        new_content = c_n.replace(t_n, replacement.replace('\r\n', '\n'), 1)
        with open('assets/css/shared-components.css', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS (normalized): Updated shared-components.css navbar to white!")
    else:
        print("ERROR: Target not found in shared-components.css!")
