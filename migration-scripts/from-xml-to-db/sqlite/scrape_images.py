#!/usr/bin/env python3
"""
scrape_images.py
----------------
Telecharge toutes les images referencees dans la table `media`
et met a jour le champ `local_path`.

Usage:
    python scrape_images.py --db wegofunk.db --output ./public/images
    python scrape_images.py --db wegofunk.db --output ./public/images --only-covers
    python scrape_images.py --db wegofunk.db --output ./public/images --workers 5 --limit 100
"""

import argparse
import logging
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("scrape_images")


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def url_to_local_path(url: str, base_dir: Path) -> Path:
    """Convertit une URL en chemin local. Ex: /photo/art/default/123.jpg"""
    parsed = urlparse(url)
    rel = parsed.path.lstrip("/")
    return base_dir / rel


def download_image(url: str, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return True  # deja telechargee
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (WegofunkMigration/1.0)"})
        with urlopen(req, timeout=15) as resp:
            dest.write_bytes(resp.read())
        return True
    except Exception as e:
        log.warning(f"Echec {url}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Scraping images Wegofunk -> local")
    parser.add_argument("--db",          default="wegofunk.db",   help="Chemin SQLite")
    parser.add_argument("--output",      default="./public/images", help="Dossier de destination")
    parser.add_argument("--workers",     type=int, default=5,     help="Telechargements paralleles")
    parser.add_argument("--limit",       type=int, default=0,     help="Limiter a N images (0 = toutes)")
    parser.add_argument("--only-covers", action="store_true",     help="Uniquement les images cover")
    args = parser.parse_args()

    base_dir = Path(args.output)
    base_dir.mkdir(parents=True, exist_ok=True)

    conn = get_connection(args.db)
    cur = conn.cursor()

    query = "SELECT id, original_url FROM media WHERE local_path IS NULL"
    if args.only_covers:
        query += " AND is_cover = 1"
    if args.limit:
        query += f" LIMIT {args.limit}"

    cur.execute(query)
    rows = cur.fetchall()
    log.info(f"{len(rows)} images a telecharger vers {base_dir}")

    ok, fail = 0, 0

    def process(media_id, url):
        local = url_to_local_path(url, base_dir)
        success = download_image(url, local)
        return media_id, local, success

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(process, row[0], row[1]): row for row in rows}
        for future in as_completed(futures):
            media_id, local, success = future.result()
            if success:
                rel = str(local.relative_to(Path(args.output).parent))
                conn.execute(
                    "UPDATE media SET local_path = ? WHERE id = ?",
                    (rel, media_id),
                )
                conn.commit()
                ok += 1
                if ok % 50 == 0:
                    log.info(f"  Progression : {ok}/{len(rows)}")
            else:
                fail += 1

    conn.close()
    log.info(f"Termine. OK: {ok} | Echecs: {fail}")


if __name__ == "__main__":
    main()
