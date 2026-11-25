from PIL import Image

im1 = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795452911691_101aaa78.jpg')
im2 = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg')

# Let's check the bottom right time of both:
crop1_clock = im1.crop((900, 530, 1024, 575))
crop2_clock = im2.crop((900, 530, 1024, 575))

crop1_clock.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\clock1.png')
crop2_clock.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\clock2.png')

# Let's check the top-left logo / URL:
im1.crop((0, 0, 500, 120)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\top1.png')
im2.crop((0, 0, 500, 120)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\top2.png')
print('Done.')
