from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\inputs_clean_check.png')
print('Inputs crop size:', im.size)
# Check color of First Name input background vs Date of Birth input background
# In inputs_clean_check.png:
# Row 1 has First Name (left) and Last Name (right)
# Row 2 has Date of Birth (left) and Gender (right)
# Let's sample pixels:
arr = np.array(im)
# Find background color of input boxes
# Sample around y=110 (row 1, First Name) and y=180 (row 2, DOB)
print('Sample row 1 input (First Name, locked):', arr[110, 100][:3])
print('Sample row 2 input (DOB, editable):', arr[180, 100][:3])
