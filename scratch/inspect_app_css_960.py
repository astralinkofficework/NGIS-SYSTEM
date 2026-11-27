with open('assets/css/app.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("Lines 955 to 985:")
for i in range(955, 985):
    print(f"{i+1}: {lines[i].rstrip()}")
