import json
import csv

INPUT_FILE = "../../data/api-wmaker-analysis/posts/post-getAll-full.json"
OUTPUT_FILE = "../../data/api-wmaker-analysis/posts/ids.csv"

with open(INPUT_FILE, encoding="utf-8") as f:
    data = json.load(f)

items = data.values() if isinstance(data, dict) else data
ids = sorted(set(a["id"] for a in items if isinstance(a, dict) and a.get("id")), key=int)

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["id"])
    writer.writerows([[i] for i in ids])

print(f"{len(ids)} ids uniques sauvegardés dans {OUTPUT_FILE}")