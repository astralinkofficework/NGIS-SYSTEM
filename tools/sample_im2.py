from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\media_1795497656807_9b3ce1a6.jpg')
arr = np.array(im)

# Let's inspect the top: URL bar and tabs
# Let's print out pixel colors along a column or sample areas
print('Top-left (0,0 to 100,50):', arr[25, 50])
# What color is y=80 (where topbar would be)?
print('y=80 x=300 (middle topbar):', arr[80, 300])
print('y=80 x=100 (left):', arr[80, 100])
print('y=80 x=800 (right):', arr[80, 800])
# What color is y=200?
print('y=200 x=500:', arr[200, 500])
# What color is y=400?
print('y=400 x=500:', arr[400, 500])
