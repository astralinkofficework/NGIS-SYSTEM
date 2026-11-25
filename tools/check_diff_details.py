import numpy as np
from PIL import Image

p1 = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795452911691_101aaa78.jpg'
p2 = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg'

im1 = np.array(Image.open(p1))
im2 = np.array(Image.open(p2))

diff = np.abs(im1.astype(int) - im2.astype(int))
print('Max diff:', np.max(diff))
print('Mean diff:', np.mean(diff))
# Where is diff > 10?
mask = np.any(diff > 10, axis=2)
print('Pixels with diff > 10:', np.sum(mask))

# Find row ranges with differences
diff_rows = np.where(np.any(mask, axis=1))[0]
if len(diff_rows) > 0:
    print('Diff rows from', diff_rows[0], 'to', diff_rows[-1])
