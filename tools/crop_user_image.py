from PIL import Image

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg')
w, h = im.size
print('Size:', w, h)

# Crop URL bar area
url_crop = im.crop((0, 0, w, 60))
url_crop.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\crop_url_bar.png')

# Crop Topbar area
topbar_crop = im.crop((0, 60, w, 150))
topbar_crop.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\crop_topbar.png')

# Crop Hero area
hero_crop = im.crop((0, 100, w, 300))
hero_crop.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\crop_hero.png')
print('Cropped successfully.')
