import json
import csv

INPUT_FILE = "../../data/api-wmaker-analysis/posts/post-getAll-full.json"
OUTPUT_FILE = "../../data/api-wmaker-analysis/posts/owners.csv"

with open(INPUT_FILE, encoding="utf-8") as f:
    articles = json.load(f)

items = articles.values() if isinstance(articles, dict) else articles
owners = sorted(set(a["owner"] for a in items if isinstance(a, dict) and a.get("owner")))

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["owner"])
    writer.writerows([[o] for o in owners])

print(f"{len(owners)} owners uniques sauvegardés dans {OUTPUT_FILE}")