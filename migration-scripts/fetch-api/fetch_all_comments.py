import os
import requests
import json

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "from-api-wmaker"

BASE_URL = "https://www.wegofunk.com/api/"
PARAMS = {
    "api_key": os.environ["WM_API_KEY"],
    "api_sig": os.environ["WM_API_SIG_COMMENT_GETALL"],
    "method": "comment.getAll",
    "format": "json",
    "status": "published",
    "order": "id",
    "per_page": 100,
}

all_comments = []

for page in range(1, 16):
    print(f"Fetching page {page}/15...")
    response = requests.get(BASE_URL, params={**PARAMS, "page": page})
    response.raise_for_status()
    data = response.json()
    all_comments.append({"page": page, "data": data})

output_path = DATA_DIR / "comments" / "comment-getAll-full.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(all_comments, f, ensure_ascii=False, indent=2)

print(f"Done. Saved to {output_path}")
