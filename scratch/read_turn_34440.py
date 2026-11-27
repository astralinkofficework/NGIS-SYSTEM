import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = [json.loads(l) for l in f]

for i in range(34440, min(len(lines), 34475)):
    e = lines[i]
    src = e.get('source')
    t = e.get('type')
    content = e.get('content')
    if content:
        print(f"[{i}] {src} {t}:\n{content[:400]}\n{'-'*40}")
