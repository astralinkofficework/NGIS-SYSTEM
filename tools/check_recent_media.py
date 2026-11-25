import os
from PIL import Image

p = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded'
files = sorted([f for f in os.listdir(p) if f.startswith('media_')], key=lambda x: os.path.getmtime(os.path.join(p, x)))

for f in files[-6:]:
    fp = os.path.join(p, f)
    try:
        im = Image.open(fp)
        print(f, im.size, im.format, os.path.getmtime(fp))
    except Exception as e:
        print(f, e)
