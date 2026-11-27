import json

with open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.system_generated\logs\transcript.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        if any(w in line for w in ['sr-info-grid', 'Current Academic Term', 'infoCurrentTerm', 'Enrollment Status']):
            d = json.loads(line)
            src = d.get('source')
            print(f"Line {i} [{src}]: {str(d.get('content'))[:200]}")
