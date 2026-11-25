import json

path = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

for idx in range(29335, len(lines)):
    d = json.loads(lines[idx])
    print(f"[{idx}] src={d.get('source')} type={d.get('type')}")
    if d.get('source') == 'USER_EXPLICIT':
        print(f"Content: {d.get('content')}")
        print(f"Media: {d.get('media')}")
