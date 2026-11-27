import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = [json.loads(l) for l in f]

for i in range(34472, min(len(lines), 34620)):
    e = lines[i]
    src = e.get('source')
    t = e.get('type')
    content = e.get('content')
    if src == 'USER_EXPLICIT':
        print(f"[{i}] USER: {content}\n{'='*40}")
    elif src == 'MODEL' and t == 'PLANNER_RESPONSE' and content:
        print(f"[{i}] MODEL: {content[:300]}\n{'-'*40}")
