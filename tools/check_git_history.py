import subprocess

# Check git log of hero.css and student-services.html
res = subprocess.run(['git', 'log', '-n', '8', '--oneline', 'pages/student/student-services.html'], capture_output=True, text=True)
print("Git log for student-services.html:")
print(res.stdout)

res2 = subprocess.run(['git', 'log', '-n', '8', '--oneline', 'assets/css/hero.css'], capture_output=True, text=True)
print("\nGit log for hero.css:")
print(res2.stdout)
