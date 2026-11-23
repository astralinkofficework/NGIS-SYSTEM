from PIL import Image

im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/verified_student-attendance_desktop_1440.png")
print("Desktop 1440 navbar background at (350, 36):", im.getpixel((350, 36)))
print("Desktop 1440 navbar background at (800, 36):", im.getpixel((800, 36)))
print("Desktop 1440 hero background at (500, 120):", im.getpixel((500, 120)))
