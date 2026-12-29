import json
import csv

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "from-api-wmaker"

INPUT_FILE = DATA_DIR / "posts" / "post-getAll-full.json"
OUTPUT_FILE = DATA_DIR / "posts" / "folder_ids.csv"

with open(INPUT_FILE, encoding="utf-8") as f:
    data = json.load(f)

items = data.values() if isinstance(data, dict) else data
folder_ids = sorted(set(a["folder_id"] for a in items if isinstance(a, dict) and a.get("folder_id")), key=int)

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["folder_id"])
    writer.writerows([[fid] for fid in folder_ids])

print(f"{len(folder_ids)} folder_ids uniques sauvegardés dans {OUTPUT_FILE}")
