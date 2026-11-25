import json

path = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl'
with open(path, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(reversed(f.readlines())):
        d = json.loads(line)
        if d.get('source') == 'USER_EXPLICIT':
            print(f"Found USER_EXPLICIT at reverse index {idx}:")
            print(json.dumps(d, indent=2))
            break
