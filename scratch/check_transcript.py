import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = f.readlines()

user_lines = [(i, json.loads(l)) for i, l in enumerate(lines) if json.loads(l).get('source') == 'USER_EXPLICIT']
print(f"Total user messages: {len(user_lines)}")
for idx, data in user_lines[-5:]:
    content = data.get('content', '')
    print(f"--- Line {idx} ({data.get('created_at')}) ---")
    print("Content preview:", repr(str(content)[:300]))
    for k in data:
        if k not in ('content', 'source', 'type'):
            print(f"  {k}: {repr(data[k])[:100]}")
