import subprocess

res = subprocess.run(['git', 'show', '1103451:assets/css/hero.css'], capture_output=True, text=True)
lines = res.stdout.splitlines()
for i, line in enumerate(lines):
    if '.hero-topbar' in line or '.hero.hero-main' in line or '.hero-body' in line:
        for j in range(max(0, i-5), min(len(lines), i+25)):
            print(f"{j+1}: {lines[j]}")
        print("="*40)
        break
