from PIL import Image

p1 = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795499764320_de0f41ca.png'
p2 = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795499783363_fac5612c.png'

im1 = Image.open(p1)
im2 = Image.open(p2)

# Save to artifacts so we can see what they are
im1.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\user_upload_check1.png')
im2.save(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\user_upload_check2.png')

print("Saved user_upload_check1.png and user_upload_check2.png to artifacts")
