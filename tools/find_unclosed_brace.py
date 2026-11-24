with open(r'assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

depth = 0
for i, line in enumerate(lines):
    # ignore comments roughly
    clean_line = line.split('/*')[0]
    for char in clean_line:
        if char == '{':
            depth += 1
        elif char == '}':
            depth -= 1
            if depth < 0:
                print(f"Excess closing brace at line {i+1}")
    if i > 2500 and depth > 0:
        # print recent lines where depth did not return to 0
        pass

print("Final depth at end of file:", depth)
