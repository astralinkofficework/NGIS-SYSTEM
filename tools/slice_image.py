from PIL import Image

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg')
print('Image size:', im.size)

# Let's crop into multiple slices so we can inspect everything on the screen:
# 1. Top bar: y = 50 to 120
# 2. Hero banner: y = 100 to 280
# 3. Form fields (First name, last name, email): y = 280 to 575
im.crop((0, 50, 1024, 120)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\slice1_topbar.png')
im.crop((0, 100, 1024, 280)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\slice2_hero.png')
im.crop((0, 260, 1024, 575)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\slice3_content.png')

# Form fields close-up:
im.crop((400, 360, 1024, 575)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\slice4_inputs.png')
print('Slices saved.')
