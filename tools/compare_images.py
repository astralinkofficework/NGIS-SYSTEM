import os
from PIL import Image, ImageChops

p1 = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795452911691_101aaa78.jpg'
p2 = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg'

im1 = Image.open(p1)
im2 = Image.open(p2)

diff = ImageChops.difference(im1, im2)
bbox = diff.getbbox()
print('Difference bbox:', bbox)
