from PIL import Image

for fname in ['media_1795499579087_edb8df26.png', 'media_1795499764320_de0f41ca.png', 'media_1795499783363_fac5612c.png']:
    p = rf'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\{fname}'
    im = Image.open(p)
    # let's sample pixel colors across the image
    print(f"--- {fname} ({im.size}) ---")
    colors = im.getcolors(maxcolors=10000)
    print(f"Unique colors count: {len(colors) if colors else '>10000'}")
    # Check top-left, middle, right colors
    print("TL:", im.getpixel((10, 10)))
    print("Center:", im.getpixel((im.width//2, im.height//2)))
    print("TR:", im.getpixel((im.width-10, 10)))
