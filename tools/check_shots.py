from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\profile_clean_transparent_desktop.png')
arr = np.array(im)
print('Screenshot size:', im.size)

# Sample topbar background (x=500, y=36):
print('Topbar background at x=500, y=36:', arr[36, 500][:3])
# Sample page background below topbar (x=500, y=100):
print('Page background below topbar at x=500, y=100:', arr[100, 500][:3])

# Save close-up of topbar
im.crop((0, 0, 1440, 90)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\topbar_clean_check.png')

# Save close-up of form inputs (First Name, Last Name, Email)
im.crop((550, 150, 1400, 450)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\inputs_clean_check.png')
print('Crops saved.')
