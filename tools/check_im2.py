from PIL import Image

im2 = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg')
print('im2 size:', im2.size)

# Save different crops of im2
im2.crop((0, 0, 1024, 150)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\im2_top.png')
im2.crop((0, 150, 1024, 350)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\im2_mid.png')
im2.crop((0, 350, 1024, 575)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\im2_bottom.png')
print('im2 crops saved.')
