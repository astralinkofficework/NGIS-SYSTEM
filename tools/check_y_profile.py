from PIL import Image

im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/debug_1024.png")
for y in range(0, 100, 5):
    print(f"y={y}: {im.getpixel((100, y))}")
