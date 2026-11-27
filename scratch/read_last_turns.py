import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = [json.loads(l) for l in f]

for i in range(35655, len(lines)):
    e = lines[i]
    src = e.get('source')
    t = e.get('type')
    tc = e.get('tool_call', {})
    if src == 'MODEL' and tc:
        print(f"[{i}] {tc.get('name')}: {list(tc.get('args', {}).keys())}")
    elif src != 'MODEL':
        print(f"[{i}] {src} {t}: {str(e.get('content'))[:100]}")
