#!/usr/bin/env python3
"""
migrate_wegofunk.py
-------------------
Migration des exports XML WMaker vers SQLite.

Usage:
    python migrate_wegofunk.py --xml backup_01-01-2012_31-12-2012.xml
    python migrate_wegofunk.py --xml backup_*.xml    # plusieurs fichiers
    python migrate_wegofunk.py --xml file.xml --dry-run
    python migrate_wegofunk.py --xml file.xml --db wegofunk.db

Aucune dépendance externe : sqlite3 est inclus dans Python standard.
"""

import argparse
import logging
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("migrate_wegofunk")

# ---------------------------------------------------------------------------
# XML namespaces WMaker / WordPress export
# ---------------------------------------------------------------------------
NS = {
    "wp":      "http://wordpress.org/export/1.0/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc":      "http://purl.org/dc/elements/1.1/",
    "excerpt": "http://wordpress.org/export/1.1/excerpt/",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _text(element, tag: str, ns: dict = NS) -> Optional[str]:
    el = element.find(tag, ns)
    if el is not None and el.text:
        return el.text.strip()
    return None


def _parse_date(date_str: Optional[str]) -> Optional[str]:
    """Parse une date RFC 2822 et retourne une chaîne ISO 8601 pour SQLite."""
    if not date_str:
        return None
    try:
        return parsedate_to_datetime(date_str).isoformat()
    except Exception:
        return None


def extract_slug(url: Optional[str]) -> Optional[str]:
    """
    Extrait le slug depuis une URL WMaker.
    Ex: https://www.wegofunk.com/iNDiG0-HiGH_a4091.html  ->  indig0-high
    """
    if not url:
        return None
    match = re.search(r"/([^/]+)_a\d+\.html", url)
    if match:
        return match.group(1).lower()
    parts = [p for p in url.rstrip("/").split("/") if p]
    return parts[-1].lower() if parts else None


def extract_wmaker_id(url: Optional[str]) -> Optional[int]:
    """Extrait l'ID WMaker depuis l'URL (_a4091 -> 4091)."""
    if not url:
        return None
    match = re.search(r"_a(\d+)\.html", url)
    return int(match.group(1)) if match else None


def extract_images(html: Optional[str]) -> list:
    if not html:
        return []
    return re.findall(
        r'src=["\']([^"\']+\.(?:jpg|jpeg|png|gif|webp)[^"\']*)["\']',
        html,
        re.IGNORECASE,
    )


def clean_image_url(url: str) -> str:
    return url.split("?")[0]


def make_unique_slug(base_slug: str, existing: set) -> str:
    """Ajoute un suffixe numérique si le slug existe déjà."""
    slug = base_slug
    counter = 2
    while slug in existing:
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug


# ---------------------------------------------------------------------------
# Connexion SQLite
# ---------------------------------------------------------------------------

def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


# ---------------------------------------------------------------------------
# Schéma SQL
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS authors (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    slug            TEXT UNIQUE NOT NULL,
    display_name    TEXT NOT NULL,
    wmaker_id       TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS categories (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    slug            TEXT UNIQUE NOT NULL,
    name            TEXT NOT NULL,
    parent_slug     TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tags (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    slug            TEXT UNIQUE NOT NULL,
    name            TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS articles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    wmaker_post_id  INTEGER UNIQUE,
    wmaker_art_id   INTEGER,
    slug            TEXT UNIQUE NOT NULL,
    title           TEXT NOT NULL,
    content_html    TEXT,
    excerpt         TEXT,
    status          TEXT NOT NULL DEFAULT 'publish',
    original_url    TEXT,
    author_id       INTEGER REFERENCES authors(id),
    published_at    TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS article_categories (
    article_id      INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES categories(id) ON DELETE CASCADE,
    PRIMARY KEY (article_id, category_id)
);

CREATE TABLE IF NOT EXISTS article_tags (
    article_id      INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    tag_id          INTEGER REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (article_id, tag_id)
);

CREATE TABLE IF NOT EXISTS media (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id      INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    original_url    TEXT NOT NULL,
    local_path      TEXT,
    mime_type       TEXT,
    is_cover        INTEGER DEFAULT 0,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_articles_slug         ON articles(slug);
CREATE INDEX IF NOT EXISTS idx_articles_published_at ON articles(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_status       ON articles(status);
CREATE INDEX IF NOT EXISTS idx_media_article_id      ON media(article_id);
"""


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    log.info("Schema SQLite cree / verifie.")


# ---------------------------------------------------------------------------
# Import des categories
# ---------------------------------------------------------------------------

def import_categories(conn: sqlite3.Connection, channel) -> dict:
    """Parse les <wp:category> du channel et les insere. Retourne {slug: id}."""
    categories = {}
    cur = conn.cursor()

    for cat in channel.findall("wp:category", NS):
        slug   = _text(cat, "wp:category_nicename", NS) or ""
        name   = _text(cat, "wp:cat_name", NS) or slug
        parent = _text(cat, "wp:category_parent", NS) or None

        cur.execute(
            """
            INSERT INTO categories (slug, name, parent_slug)
            VALUES (?, ?, ?)
            ON CONFLICT(slug) DO UPDATE
                SET name        = excluded.name,
                    parent_slug = excluded.parent_slug
            """,
            (slug, name, parent),
        )
        cur.execute("SELECT id FROM categories WHERE slug = ?", (slug,))
        row = cur.fetchone()
        if row:
            categories[slug] = row[0]

    conn.commit()
    log.info(f"  {len(categories)} categories importees.")
    return categories


# ---------------------------------------------------------------------------
# Auteurs
# ---------------------------------------------------------------------------

def resolve_author(
    conn: sqlite3.Connection,
    creator: Optional[str],
    contributor: Optional[str],
) -> Optional[int]:

    if not creator and not contributor:
        return None

    if creator:
        slug         = re.sub(r"[^a-z0-9]+", "-", creator.lower()).strip("-")
        display_name = creator.replace("-", " ").strip()
        wmaker_id    = contributor
    else:
        slug         = f"author-{contributor}"
        display_name = f"Auteur #{contributor}"
        wmaker_id    = contributor

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO authors (slug, display_name, wmaker_id)
        VALUES (?, ?, ?)
        ON CONFLICT(slug) DO UPDATE
            SET wmaker_id = COALESCE(excluded.wmaker_id, authors.wmaker_id)
        """,
        (slug, display_name, wmaker_id),
    )
    cur.execute("SELECT id FROM authors WHERE slug = ?", (slug,))
    row = cur.fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Import d'un article
# ---------------------------------------------------------------------------

def import_item(
    conn: sqlite3.Connection,
    item,
    categories_map: dict,
    existing_slugs: set,
    dry_run: bool = False,
) -> Optional[int]:

    title        = _text(item, "title") or "Sans titre"
    link         = _text(item, "link")
    pub_date     = _parse_date(_text(item, "pubDate"))
    status       = _text(item, "wp:status") or "publish"
    post_id      = _text(item, "wp:post_id")
    creator      = _text(item, "dc:creator")
    contributor  = _text(item, "dc:contributor")
    content_html = _text(item, "content:encoded")
    excerpt      = _text(item, "excerpt:encoded")

    base_slug      = extract_slug(link)
    wmaker_art_id  = extract_wmaker_id(link)
    wmaker_post_id = int(post_id) if post_id else None

    if not base_slug:
        base_slug = f"article-{wmaker_post_id or wmaker_art_id or 'unknown'}"

    slug = make_unique_slug(base_slug, existing_slugs)
    existing_slugs.add(slug)

    cat_slugs = [c.text for c in item.findall("category") if c.text]
    images    = extract_images(content_html)

    if dry_run:
        log.info(f"  [DRY-RUN] {title[:60]} | slug={slug} | cats={cat_slugs} | imgs={len(images)}")
        return None

    author_id = resolve_author(conn, creator, contributor)
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO articles
            (wmaker_post_id, wmaker_art_id, slug, title, content_html,
             excerpt, status, original_url, author_id, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(wmaker_post_id) DO UPDATE
            SET title        = excluded.title,
                content_html = excluded.content_html,
                status       = excluded.status,
                updated_at   = datetime('now')
        """,
        (
            wmaker_post_id, wmaker_art_id, slug, title, content_html,
            excerpt, status, link, author_id, pub_date,
        ),
    )
    cur.execute("SELECT id FROM articles WHERE wmaker_post_id = ?", (wmaker_post_id,))
    row = cur.fetchone()
    if not row:
        return None
    article_id = row[0]

    for cat_slug in cat_slugs:
        cat_id = categories_map.get(cat_slug)
        if cat_id:
            cur.execute(
                "INSERT OR IGNORE INTO article_categories (article_id, category_id) VALUES (?, ?)",
                (article_id, cat_id),
            )

    for idx, img_url in enumerate(images):
        clean_url = clean_image_url(img_url)
        cur.execute(
            "INSERT OR IGNORE INTO media (article_id, original_url, is_cover) VALUES (?, ?, ?)",
            (article_id, clean_url, 1 if idx == 0 else 0),
        )

    conn.commit()
    return article_id


# ---------------------------------------------------------------------------
# Import d'un fichier XML
# ---------------------------------------------------------------------------

def import_xml_file(
    conn: sqlite3.Connection,
    xml_path: Path,
    dry_run: bool = False,
) -> dict:

    log.info(f"Parsing {xml_path.name} ...")
    tree    = ET.parse(xml_path)
    root    = tree.getroot()
    channel = root.find("channel")
    items   = channel.findall("item")

    stats = {"total": len(items), "imported": 0, "skipped": 0, "errors": 0}
    log.info(f"  {len(items)} articles trouves.")

    categories_map = import_categories(conn, channel)

    cur = conn.cursor()
    cur.execute("SELECT slug FROM articles")
    existing_slugs = {row[0] for row in cur.fetchall()}

    for item in items:
        try:
            art_id = import_item(conn, item, categories_map, existing_slugs, dry_run=dry_run)
            if art_id or dry_run:
                stats["imported"] += 1
            else:
                stats["skipped"] += 1
        except Exception as e:
            title = _text(item, "title") or "?"
            log.error(f"  Erreur sur '{title[:50]}': {e}")
            stats["errors"] += 1

    return stats


# ---------------------------------------------------------------------------
# Point d'entree
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Migration WMaker XML -> SQLite")
    parser.add_argument("--xml",     nargs="+", required=True, help="Fichier(s) XML WMaker")
    parser.add_argument("--db",      default="wegofunk.db",    help="Chemin SQLite (defaut: wegofunk.db)")
    parser.add_argument("--dry-run", action="store_true",      help="Simulation sans ecriture")
    args = parser.parse_args()

    if args.dry_run:
        log.info("=== MODE DRY-RUN : aucune ecriture en base ===")

    conn = get_connection(args.db)
    log.info(f"Base SQLite : {args.db}")

    if not args.dry_run:
        create_schema(conn)

    total = {"total": 0, "imported": 0, "skipped": 0, "errors": 0}

    for xml_path_str in args.xml:
        xml_path = Path(xml_path_str)
        if not xml_path.exists():
            log.warning(f"Fichier introuvable : {xml_path}")
            continue
        stats = import_xml_file(conn, xml_path, dry_run=args.dry_run)
        for k in total:
            total[k] += stats[k]
        log.info(f"  Resultat {xml_path.name}: {stats}")

    conn.close()
    log.info("=" * 50)
    log.info(f"MIGRATION TERMINEE : {total}")
    log.info("=" * 50)


if __name__ == "__main__":
    main()
