from PIL import Image
import numpy as np

im = Image.open(r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\inputs_clean_check.png')
arr = np.array(im)

# Let's find columns and rows where borders/inputs are
# By looking for pixels that are grey or borders
borders = np.where((arr[:, :, 0] < 240) & (arr[:, :, 1] < 240) & (arr[:, :, 2] < 240))
print('Border y range:', borders[0].min(), borders[0].max())
print('Border x range:', borders[1].min(), borders[1].max())

# Let's find background of pf2-input-readonly
# In CSS: .pf2-input-readonly { background: var(--surface-2, #F7F9F7) !important; }
# Let's check computed style of #pf2First
