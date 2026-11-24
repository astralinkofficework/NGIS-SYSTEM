import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript_full.jsonl', 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if 28000 <= idx <= 28085:
            d = json.loads(line)
            src = d.get('source', '')
            if 'USER' in src:
                print(f"[{idx}] USER:")
                print(d.get('content'))
                if d.get('files'):
                    print("Files:", d.get('files'))
