from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg')
arr = np.array(im)

# Check column x=500 for where it is green [23, 107, 69]
for y in range(50, 250):
    r, g, b = arr[y, 500][:3]
    # is it greenish?
    is_green = (g > 80 and r < 50 and b < 80)
    print(f'y={y}: RGB=({r},{g},{b}) green={is_green}')
