#!/usr/bin/env python3
"""
scrape_images.py
----------------
Télécharge toutes les images référencées dans la table `media`
et met à jour le champ `local_path`.

Usage:
    python scrape_images.py --output ./public/images --workers 5
"""

import argparse
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlretrieve, Request, urlopen

import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("scrape_images")


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "wegofunk"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def url_to_local_path(url: str, base_dir: Path) -> Path:
    """Convertit une URL en chemin local relatif."""
    parsed = urlparse(url)
    # ex: /photo/art/default/4327212-6528632.jpg
    rel = parsed.path.lstrip("/")
    return base_dir / rel


def download_image(url: str, dest: Path) -> bool:
    """Télécharge une image. Retourne True si succès."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return True  # déjà téléchargée
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (WegofunkMigration/1.0)"})
        with urlopen(req, timeout=10) as response:
            dest.write_bytes(response.read())
        return True
    except Exception as e:
        log.warning(f"Échec {url}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="./public/images", help="Dossier de destination")
    parser.add_argument("--workers", type=int, default=5, help="Téléchargements parallèles")
    parser.add_argument("--limit", type=int, default=0, help="Limiter à N images (0 = toutes)")
    parser.add_argument("--only-covers", action="store_true", help="Télécharger uniquement les covers")
    args = parser.parse_args()

    base_dir = Path(args.output)
    base_dir.mkdir(parents=True, exist_ok=True)

    conn = get_connection()
    cur = conn.cursor()

    query = "SELECT id, original_url FROM media WHERE local_path IS NULL"
    if args.only_covers:
        query += " AND is_cover = TRUE"
    if args.limit:
        query += f" LIMIT {args.limit}"

    cur.execute(query)
    rows = cur.fetchall()
    log.info(f"{len(rows)} images à télécharger.")

    ok, fail = 0, 0

    def process(media_id, url):
        local = url_to_local_path(url, base_dir)
        success = download_image(url, local)
        return media_id, url, local, success

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(process, mid, url): (mid, url) for mid, url in rows}
        for future in as_completed(futures):
            media_id, url, local, success = future.result()
            if success:
                # Stocker le chemin relatif (pour le front Next.js)
                rel_path = str(local.relative_to(base_dir.parent)) if local.is_relative_to(base_dir.parent) else str(local)
                with conn.cursor() as uc:
                    uc.execute("UPDATE media SET local_path = %s WHERE id = %s", (rel_path, media_id))
                conn.commit()
                ok += 1
            else:
                fail += 1

    conn.close()
    log.info(f"Terminé. OK: {ok} | Échecs: {fail}")


if __name__ == "__main__":
    main()
