from PIL import Image

im = Image.open(r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795419232030_fa6c8cbc.png")
print("User Image Size:", im.size)
print("Pixel at (20, 20):", im.getpixel((20, 20)))
print("Pixel at (100, 20):", im.getpixel((100, 20)))
print("Pixel at (100, 60):", im.getpixel((100, 60)))
print("Pixel at (100, 80):", im.getpixel((100, 80)))
print("Pixel at (100, 100):", im.getpixel((100, 100)))
