import os

for root, dirs, files in os.walk('.'):
    if 'overlap.css' in files:
        print(os.path.join(root, 'overlap.css'))
