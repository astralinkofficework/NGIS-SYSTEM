with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("--- Lines 20-55 ---")
print(''.join(lines[18:55]))
print("--- Lines 960-1020 ---")
print(''.join(lines[960:1020]))
