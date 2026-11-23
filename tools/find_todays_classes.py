import glob, re

patterns = ["Today's Classes", "todays-classes", "today-classes", "todaysClasses", "todayClasses", "todays-schedule", "todaySchedule"]

results = []
for fpath in glob.glob("pages/student/**/*.*", recursive=True) + glob.glob("assets/**/*.*", recursive=True):
    if fpath.endswith((".html", ".js", ".css")):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            for p in patterns:
                if p.lower() in content.lower():
                    results.append((fpath, p))
                    print(f"Matched {p} in {fpath}")
                    break
        except Exception as e:
            pass
