from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\admin_topbar_left.png')
arr = np.array(im)
print('Shape:', arr.shape)
# Find non-background pixels (background is [247, 249, 247])
bg = np.array([247, 249, 247])
diff = np.abs(arr[:, :, :3] - bg)
non_bg = np.where(np.any(diff > 10, axis=2))
print('Non-bg rows:', non_bg[0].min() if len(non_bg[0]) else None, non_bg[0].max() if len(non_bg[0]) else None)
print('Non-bg cols:', non_bg[1].min() if len(non_bg[1]) else None, non_bg[1].max() if len(non_bg[1]) else None)
