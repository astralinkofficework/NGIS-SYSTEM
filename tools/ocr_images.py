import subprocess

for fname in ['media_1795499764320_de0f41ca.png', 'media_1795499783363_fac5612c.png']:
    p = rf'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\.user_uploaded\{fname}'
    print(f"Checking {fname}...")
    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(p))
        print("OCR:", text.strip())
    except Exception as e:
        print("pytesseract error:", e)
