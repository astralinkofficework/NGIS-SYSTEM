from PIL import Image

for fname in ['media_1795499579087_edb8df26.png', 'media_1795499764320_de0f41ca.png', 'media_1795499783363_fac5612c.png']:
    p = rf'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\{fname}'
    im = Image.open(p)
    print(fname, im.size, im.mode)
