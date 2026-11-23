from PIL import Image

im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/seamless_tablet_1024.png")
crop = im.crop((0, 0, 1024, 200))
crop.save("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/seamless_crop_1024.png")
print("Cropped successfully!")
