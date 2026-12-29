import os
import requests
import json
import time

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "from-api-wmaker"

API_BASE = "https://www.wegofunk.com/api/"
API_KEY = os.environ["WM_API_KEY"]
API_SIG = os.environ["WM_API_SIG_TAG_GETALL"]
PER_PAGE = 100
START_PAGE = 1
END_PAGE = 27
OUTPUT_FILE = DATA_DIR / "tags" / "tag-getAll-full.json"

all_tags = []

for page in range(START_PAGE, END_PAGE + 1):
    params = {
        "api_key": API_KEY,
        "api_sig": API_SIG,
        "method": "tag.getAll",
        "format": "json",
        "page": page,
        "per_page": PER_PAGE,
        "order_type": "DESC",
        "order": "tag",
    }

    print(f"Page {page}/{END_PAGE}...", end=" ", flush=True)

    try:
        response = requests.get(API_BASE, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        if not data:
            print("vide — arrêt.")
            break

        tags = list(data.values()) if isinstance(data, dict) else data
        all_tags.extend(tags)
        print(f"{len(tags)} tags récupérés (total : {len(all_tags)})")

    except requests.exceptions.RequestException as e:
        print(f"ERREUR : {e}")
        break

    time.sleep(0.3)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_tags, f, ensure_ascii=False, indent=2)

print(f"\nTerminé. {len(all_tags)} tags sauvegardés dans {OUTPUT_FILE}")
