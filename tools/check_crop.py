from PIL import Image

im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/debug_attendance_desktop.png")
# Crop the top 120px
crop = im.crop((256, 0, 1440, 120))
crop.save("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/debug_crop.png")

# Check pixel colors at (300, 36) - which is inside navbar
print("Pixel at (300, 36):", im.getpixel((300, 36)))
print("Pixel at (300, 10):", im.getpixel((300, 10)))
print("Pixel at (500, 36) [search bar area]:", im.getpixel((500, 36)))
