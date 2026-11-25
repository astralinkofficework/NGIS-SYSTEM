from PIL import Image
import numpy as np

for name, path in [
    ('media_1795452047368_4ef7c7bc.png', r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795452047368_4ef7c7bc.png'),
    ('media_1795452911691_101aaa78.jpg', r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795452911691_101aaa78.jpg'),
    ('media_1795497656807_9b3ce1a6.jpg', r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg'),
]:
    im = Image.open(path)
    arr = np.array(im)
    print(f'{name}: shape={arr.shape}, mean_rgb={arr.mean(axis=(0,1))[:3]}')
