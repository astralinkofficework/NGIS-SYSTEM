from PIL import Image

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\admin_dashboard_transparent_topbar.png')
# Crop the left part of the topbar (x=256 to 600, y=0 to 80)
im.crop((256, 0, 700, 80)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\admin_topbar_left.png')
print('Saved admin_topbar_left.png')
