with open("assets/css/navbar.css", "r", encoding="utf-8") as f:
    lines = f.readlines()

depth = 0
for i, line in enumerate(lines, 1):
    # count { and } ignoring strings/comments
    # basic count
    open_cnt = line.count('{')
    close_cnt = line.count('}')
    depth += open_cnt - close_cnt
    if i in [835, 836, 837, 850, 851, 852, 853, 860, 861, 862]:
        print(f"Line {i} (depth={depth}): {line.strip()}")

print("Final depth at end of file:", depth)
