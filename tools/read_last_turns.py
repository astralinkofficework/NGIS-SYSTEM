import json

path = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines: {len(lines)}")
for idx in range(max(0, len(lines)-15), len(lines)):
    try:
        data = json.loads(lines[idx])
        src = data.get('source')
        tp = data.get('type')
        c = str(data.get('content', ''))
        tcs = [tc['name'] for tc in data.get('tool_calls', [])]
        print(f"[{idx}] src={src} type={tp} tools={tcs} content={c[:100]}")
    except Exception as e:
        print(f"[{idx}] error: {e}")
