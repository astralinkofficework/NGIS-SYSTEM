from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\admin_topbar_crop.png')
arr = np.array(im)

print('Sidebar area (x=100, y=40):', arr[40, 100][:3])
print('Navbar area (x=500, y=40):', arr[40, 500][:3])
print('Navbar search input (x=500, y=36):', arr[36, 500][:3])
print('Navbar right area (x=1200, y=40):', arr[40, 1200][:3])
