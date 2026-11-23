from PIL import Image

im = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/verified_student-attendance_tablet_1024.png")
crop = im.crop((0, 0, 1024, 130))
crop.save("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/fixed_attendance_topbar_1024.png")

im_desk = Image.open("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/verified_student-attendance_desktop_1440.png")
crop_desk = im_desk.crop((256, 0, 1440, 130))
crop_desk.save("C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/fixed_attendance_topbar_desktop.png")

print("Both crops saved successfully!")
