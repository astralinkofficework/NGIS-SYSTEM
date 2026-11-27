with open('assets/css/app.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

content_to_replace = "".join(lines[974:1186])
print(f"Length of block: {len(content_to_replace)} chars, {len(lines[974:1186])} lines")
print("First 3 lines:")
print("".join(lines[974:977]))
print("Last 3 lines:")
print("".join(lines[1183:1186]))
