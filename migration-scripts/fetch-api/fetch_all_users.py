import os
import requests
import json
import time

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "from-api-wmaker"

API_BASE = "https://www.wegofunk.com/api/"
API_KEY = os.environ["WM_API_KEY"]
API_SIG = os.environ["WM_API_SIG_USER_GETALL"]
PER_PAGE = 100
START_PAGE = 1
END_PAGE = 9
OUTPUT_FILE = DATA_DIR / "users" / "user-getAll-full.json"

all_users = []

for page in range(START_PAGE, END_PAGE + 1):
    params = {
        "api_key": API_KEY,
        "api_sig": API_SIG,
        "method": "user.getAll",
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

        users = list(data.values()) if isinstance(data, dict) else data
        all_users.extend(users)
        print(f"{len(users)} users récupérés (total : {len(all_users)})")

    except requests.exceptions.RequestException as e:
        print(f"ERREUR : {e}")
        break

    time.sleep(0.3)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_users, f, ensure_ascii=False, indent=2)

print(f"\nTerminé. {len(all_users)} users sauvegardés dans {OUTPUT_FILE}")
