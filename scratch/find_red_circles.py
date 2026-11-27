import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    lines = [json.loads(l) for l in f]

for i, e in enumerate(lines):
    if e.get('source') == 'USER_EXPLICIT':
        content = e.get('content', '')
        if any(w in content.lower() for w in ['circle', 'red', 'remove', 'change', 'like other', 'bold']):
            print(f"[{i}] {content[:150]}\n")
