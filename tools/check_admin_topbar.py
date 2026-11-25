from PIL import Image

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\admin_dashboard_transparent_topbar.png')
print('admin_dashboard_transparent_topbar size:', im.size)
im.crop((0, 0, im.size[0], 120)).save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\admin_topbar_crop.png')
print('Cropped topbar.')
