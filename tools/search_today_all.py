import glob

for fpath in glob.glob("**/*.*", recursive=True):
    if fpath.endswith((".js", ".css", ".html")):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            if "TODAY_CLASSES" in content or "todayClassesList" in content:
                print(f"Found in {fpath}")
        except:
            pass
