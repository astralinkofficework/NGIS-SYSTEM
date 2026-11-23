from PIL import Image

im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/hero_outline.png")
red_pixels = []
for y in range(0, 320):
    for x in [10, 100, 500, 1000]:
        px = im.getpixel((x, y))
        if px[0] > 200 and px[1] < 50 and px[2] < 50:
            red_pixels.append((x, y, px))
print("Red pixels found:", red_pixels[:20])
