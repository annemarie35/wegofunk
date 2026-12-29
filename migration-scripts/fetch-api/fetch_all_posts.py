import os
import requests
import json
import time

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "from-api-wmaker"

API_BASE = "https://www.wegofunk.com/api/"
API_KEY = os.environ["WM_API_KEY"]
API_SIG = os.environ["WM_API_SIG_POST_GETALL"]
PER_PAGE = 100
START_PAGE = 1
END_PAGE = 40
OUTPUT_FILE = DATA_DIR / "posts" / "post-getAll-full.json"

all_articles = []

for page in range(START_PAGE, END_PAGE + 1):
    params = {
        "api_key": API_KEY,
        "api_sig": API_SIG,
        "method": "post.getAll",
        "format": "json",
        "status": "",
        "page": page,
        "per_page": PER_PAGE,
        "order": "id",
    }

    print(f"Page {page}/{END_PAGE}...", end=" ", flush=True)

    try:
        response = requests.get(API_BASE, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        if not data:
            print("vide — arrêt.")
            break

        articles = list(data.values()) if isinstance(data, dict) else data
        all_articles.extend(articles)
        print(f"{len(articles)} articles récupérés (total : {len(all_articles)})")

    except requests.exceptions.RequestException as e:
        print(f"ERREUR : {e}")
        break

    time.sleep(0.3)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_articles, f, ensure_ascii=False, indent=2)

print(f"\nTerminé. {len(all_articles)} articles sauvegardés dans {OUTPUT_FILE}")
