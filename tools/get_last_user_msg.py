import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if 'USER' in line:
            data = json.loads(line)
            if data.get('type') == 'USER_INPUT' or 'USER' in str(data.get('source')):
                c = str(data.get('content', ''))
                print(f"[{idx}] {data.get('source')} | {c[:120]}...")
                if data.get('files'):
                    print(f"     files: {data.get('files')}")
