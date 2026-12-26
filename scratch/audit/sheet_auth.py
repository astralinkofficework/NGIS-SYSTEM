"""Build contact sheets from captured student page screenshots."""
import os, sys
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "auth")
ORDER = ["student", "announcements", "calendar", "timetable", "notebook", "assignments",
         "exams", "grades", "profile", "notifications", "lost-found", "services",
         "departments", "department", "lessons", "lesson-details"]


def sheet(label, names, cols, cell_w, cell_h, out_name, top_crop=0):
    rows = (len(names) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (235, 238, 235))
    for i, n in enumerate(names):
        p = os.path.join(OUT, f"{label}-{n}.png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        if top_crop:
            im = im.crop((0, 0, im.width, min(im.height, top_crop)))
        # scale to fit cell
        r = min((cell_w - 8) / im.width, (cell_h - 8) / im.height)
        im2 = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))))
        x = (i % cols) * cell_w + (cell_w - im2.width) // 2
        y = (i // cols) * cell_h + (cell_h - im2.height) // 2
        canvas.paste(im2, (x, y))
    canvas.save(os.path.join(OUT, out_name))
    print("wrote", out_name, canvas.size)


if __name__ == "__main__":
    sheet("desktop", ORDER[:4], 2, 900, 620, "asheet-desktop-1.png", top_crop=1800)
    sheet("desktop", ORDER[4:8], 2, 900, 620, "asheet-desktop-2.png", top_crop=1800)
    sheet("desktop", ORDER[8:12], 2, 900, 620, "asheet-desktop-3.png", top_crop=1800)
    sheet("desktop", ORDER[12:16], 2, 900, 620, "asheet-desktop-4.png", top_crop=1800)
    sheet("mobile", ORDER[:6], 3, 300, 640, "asheet-mobile-1.png", top_crop=1600)
    sheet("mobile", ORDER[6:12], 3, 300, 640, "asheet-mobile-2.png", top_crop=1600)
    sheet("mobile", ORDER[12:16], 3, 300, 640, "asheet-mobile-3.png", top_crop=1600)
