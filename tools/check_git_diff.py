import subprocess

res = subprocess.run(['git', 'diff', 'pages/shared/departments.html'], capture_output=True, text=True, encoding='utf-8')
print('=== Git Diff Output ===')
print(res.stdout[:2500])
if len(res.stdout) > 2500:
    print('...\n[Diff continues]')
