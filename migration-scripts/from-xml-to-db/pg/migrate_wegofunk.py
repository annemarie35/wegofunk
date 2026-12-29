#!/usr/bin/env python3
"""
migrate_wegofunk.py
-------------------
Migration des exports XML WMaker vers PostgreSQL.

Usage:
    python migrate_wegofunk.py --xml backup_01-01-2012_31-12-2012.xml
    python migrate_wegofunk.py --xml *.xml          # plusieurs fichiers
    python migrate_wegofunk.py --xml file.xml --dry-run

Config DB via variables d'environnement (ou fichier .env) :
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
"""

import argparse
import logging
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Optional

import psycopg2
import psycopg2.extras
from psycopg2.extensions import connection as PgConnection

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
    """Retourne le texte d'un sous-élément ou None."""
    el = element.find(tag, ns)
    if el is not None and el.text:
        return el.text.strip()
    return None


def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse une date RFC 2822 en objet datetime timezone-aware."""
    if not date_str:
        return None
    try:
        return parsedate_to_datetime(date_str)
    except Exception:
        return None


def extract_slug(url: Optional[str]) -> Optional[str]:
    """
    Extrait le slug depuis une URL WMaker.
    Ex: https://www.wegofunk.com/iNDiG0-HiGH_a4091.html  →  indig0-high
    """
    if not url:
        return None
    match = re.search(r"/([^/]+)_a\d+\.html", url)
    if match:
        return match.group(1).lower()
    # Fallback : dernière partie du path
    parts = [p for p in url.rstrip("/").split("/") if p]
    return parts[-1].lower() if parts else None


def extract_wmaker_id(url: Optional[str]) -> Optional[int]:
    """Extrait l'ID WMaker depuis l'URL (_a4091 → 4091)."""
    if not url:
        return None
    match = re.search(r"_a(\d+)\.html", url)
    return int(match.group(1)) if match else None


def extract_images(html: Optional[str]) -> list[str]:
    """Retourne la liste des URLs d'images présentes dans le contenu HTML."""
    if not html:
        return []
    return re.findall(
        r'src=["\']([^"\']+\.(?:jpg|jpeg|png|gif|webp)[^"\']*)["\']',
        html,
        re.IGNORECASE,
    )


def clean_image_url(url: str) -> str:
    """Supprime les query params de version (?v=xxx)."""
    return url.split("?")[0]


# ---------------------------------------------------------------------------
# Connexion PostgreSQL
# ---------------------------------------------------------------------------

def get_connection() -> PgConnection:
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "wegofunk"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


# ---------------------------------------------------------------------------
# Schéma SQL
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
-- Extension pour UUID (optionnel, on utilise serial ici)
CREATE EXTENSION IF NOT EXISTS unaccent;

-- Auteurs
CREATE TABLE IF NOT EXISTS authors (
    id              SERIAL PRIMARY KEY,
    slug            TEXT UNIQUE NOT NULL,
    display_name    TEXT NOT NULL,
    wmaker_id       TEXT,                   -- ID numérique WMaker si connu
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Catégories (hiérarchiques)
CREATE TABLE IF NOT EXISTS categories (
    id              SERIAL PRIMARY KEY,
    slug            TEXT UNIQUE NOT NULL,
    name            TEXT NOT NULL,
    parent_slug     TEXT,                   -- référence à categories.slug
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Tags
CREATE TABLE IF NOT EXISTS tags (
    id              SERIAL PRIMARY KEY,
    slug            TEXT UNIQUE NOT NULL,
    name            TEXT NOT NULL
);

-- Articles
CREATE TABLE IF NOT EXISTS articles (
    id              SERIAL PRIMARY KEY,
    wmaker_post_id  INTEGER UNIQUE,         -- wp:post_id
    wmaker_art_id   INTEGER,                -- ID extrait de l'URL (_aXXXX)
    slug            TEXT UNIQUE NOT NULL,
    title           TEXT NOT NULL,
    content_html    TEXT,
    excerpt         TEXT,
    status          TEXT NOT NULL DEFAULT 'publish',  -- publish | private | draft
    original_url    TEXT,
    author_id       INTEGER REFERENCES authors(id),
    published_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Relation articles <-> catégories
CREATE TABLE IF NOT EXISTS article_categories (
    article_id      INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES categories(id) ON DELETE CASCADE,
    PRIMARY KEY (article_id, category_id)
);

-- Relation articles <-> tags
CREATE TABLE IF NOT EXISTS article_tags (
    article_id      INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    tag_id          INTEGER REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (article_id, tag_id)
);

-- Médias (images extraites du contenu)
CREATE TABLE IF NOT EXISTS media (
    id              SERIAL PRIMARY KEY,
    article_id      INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    original_url    TEXT NOT NULL,
    local_path      TEXT,                   -- rempli après scraping
    mime_type       TEXT,
    is_cover        BOOLEAN DEFAULT FALSE,  -- première image = cover
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Index utiles
CREATE INDEX IF NOT EXISTS idx_articles_slug         ON articles(slug);
CREATE INDEX IF NOT EXISTS idx_articles_published_at ON articles(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_status       ON articles(status);
CREATE INDEX IF NOT EXISTS idx_media_article_id      ON media(article_id);
"""


def create_schema(conn: PgConnection) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    log.info("Schéma PostgreSQL créé / vérifié.")


# ---------------------------------------------------------------------------
# Import des catégories (depuis le header <channel> du XML)
# ---------------------------------------------------------------------------

def import_categories(conn: PgConnection, channel) -> dict[str, int]:
    """
    Parse les <wp:category> du channel et les insère en BDD.
    Retourne un dict {slug: id}.
    """
    categories = {}
    rows = []

    for cat in channel.findall("wp:category", NS):
        slug = _text(cat, "wp:category_nicename", NS) or ""
        name = _text(cat, "wp:cat_name", NS) or slug
        parent = _text(cat, "wp:category_parent", NS) or None
        rows.append((slug, name, parent))

    with conn.cursor() as cur:
        for slug, name, parent_slug in rows:
            cur.execute(
                """
                INSERT INTO categories (slug, name, parent_slug)
                VALUES (%s, %s, %s)
                ON CONFLICT (slug) DO UPDATE
                    SET name = EXCLUDED.name,
                        parent_slug = EXCLUDED.parent_slug
                RETURNING id
                """,
                (slug, name, parent_slug),
            )
            row = cur.fetchone()
            if row:
                categories[slug] = row[0]

    conn.commit()
    log.info(f"  {len(categories)} catégories importées.")
    return categories


# ---------------------------------------------------------------------------
# Import / résolution des auteurs
# ---------------------------------------------------------------------------

def resolve_author(conn: PgConnection, creator: Optional[str], contributor: Optional[str]) -> Optional[int]:
    """
    Résout ou crée un auteur. Priorité à dc:creator (nom texte).
    dc:contributor contient parfois un ID numérique WMaker.
    """
    if not creator and not contributor:
        return None

    if creator:
        slug = re.sub(r"[^a-z0-9]+", "-", creator.lower()).strip("-")
        display_name = creator.replace("-", " ").strip()
        wmaker_id = contributor  # peut être l'ID numérique
    else:
        slug = f"author-{contributor}"
        display_name = f"Auteur #{contributor}"
        wmaker_id = contributor

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO authors (slug, display_name, wmaker_id)
            VALUES (%s, %s, %s)
            ON CONFLICT (slug) DO UPDATE
                SET wmaker_id = COALESCE(EXCLUDED.wmaker_id, authors.wmaker_id)
            RETURNING id
            """,
            (slug, display_name, wmaker_id),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Import d'un article
# ---------------------------------------------------------------------------

def import_item(
    conn: PgConnection,
    item,
    categories_map: dict[str, int],
    dry_run: bool = False,
) -> Optional[int]:
    """
    Importe un <item> XML en base. Retourne l'id de l'article inséré ou None.
    """
    title       = _text(item, "title") or "Sans titre"
    link        = _text(item, "link")
    pub_date    = _parse_date(_text(item, "pubDate"))
    status      = _text(item, "wp:status") or "publish"
    post_id     = _text(item, "wp:post_id")
    creator     = _text(item, "dc:creator")
    contributor = _text(item, "dc:contributor")
    content_html = _text(item, "content:encoded")
    excerpt     = _text(item, "excerpt:encoded")

    slug        = extract_slug(link)
    wmaker_art_id = extract_wmaker_id(link)
    wmaker_post_id = int(post_id) if post_id else None

    # Slugs dupliqués entre fichiers XML d'années différentes → suffixer si besoin
    if not slug:
        slug = f"article-{wmaker_post_id or wmaker_art_id or 'unknown'}"

    cat_elements = item.findall("category")
    cat_slugs = [c.text for c in cat_elements if c.text]

    images = extract_images(content_html)

    if dry_run:
        log.info(f"  [DRY-RUN] {title[:60]} | {slug} | cats={cat_slugs} | imgs={len(images)}")
        return None

    # Auteur
    author_id = resolve_author(conn, creator, contributor)

    with conn.cursor() as cur:
        # Insérer l'article (idempotent sur wmaker_post_id)
        cur.execute(
            """
            INSERT INTO articles
                (wmaker_post_id, wmaker_art_id, slug, title, content_html,
                 excerpt, status, original_url, author_id, published_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (wmaker_post_id) DO UPDATE
                SET title        = EXCLUDED.title,
                    content_html = EXCLUDED.content_html,
                    status       = EXCLUDED.status,
                    updated_at   = NOW()
            RETURNING id
            """,
            (
                wmaker_post_id, wmaker_art_id, slug, title, content_html,
                excerpt, status, link, author_id, pub_date,
            ),
        )
        row = cur.fetchone()
        if not row:
            return None
        article_id = row[0]

        # Catégories
        for cat_slug in cat_slugs:
            cat_id = categories_map.get(cat_slug)
            if cat_id:
                cur.execute(
                    """
                    INSERT INTO article_categories (article_id, category_id)
                    VALUES (%s, %s) ON CONFLICT DO NOTHING
                    """,
                    (article_id, cat_id),
                )

        # Médias
        for idx, img_url in enumerate(images):
            clean_url = clean_image_url(img_url)
            is_cover = (idx == 0)
            cur.execute(
                """
                INSERT INTO media (article_id, original_url, is_cover)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (article_id, clean_url, is_cover),
            )

    conn.commit()
    return article_id


# ---------------------------------------------------------------------------
# Import d'un fichier XML complet
# ---------------------------------------------------------------------------

def import_xml_file(conn: PgConnection, xml_path: Path, dry_run: bool = False) -> dict:
    log.info(f"Parsing {xml_path.name} ...")
    tree = ET.parse(xml_path)
    root = tree.getroot()
    channel = root.find("channel")

    stats = {"total": 0, "imported": 0, "skipped": 0, "errors": 0}

    # 1. Catégories
    categories_map = import_categories(conn, channel)

    # 2. Articles
    items = channel.findall("item")
    stats["total"] = len(items)
    log.info(f"  {len(items)} articles trouvés.")

    for item in items:
        try:
            art_id = import_item(conn, item, categories_map, dry_run=dry_run)
            if art_id or dry_run:
                stats["imported"] += 1
            else:
                stats["skipped"] += 1
        except Exception as e:
            title = _text(item, "title") or "?"
            log.error(f"  Erreur sur '{title[:50]}': {e}")
            conn.rollback()
            stats["errors"] += 1

    return stats


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Migration WMaker XML → PostgreSQL")
    parser.add_argument("--xml", nargs="+", required=True, help="Fichier(s) XML WMaker")
    parser.add_argument("--dry-run", action="store_true", help="Simulation sans écriture en BDD")
    parser.add_argument("--create-schema", action="store_true", default=True,
                        help="Créer le schéma si inexistant (défaut: True)")
    args = parser.parse_args()

    if args.dry_run:
        log.info("=== MODE DRY-RUN : aucune écriture en base ===")

    # Connexion
    try:
        conn = get_connection()
        log.info("Connexion PostgreSQL OK.")
    except Exception as e:
        log.error(f"Impossible de se connecter à PostgreSQL : {e}")
        log.error("Vérifiez DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD")
        sys.exit(1)

    # Schéma
    if args.create_schema and not args.dry_run:
        create_schema(conn)

    # Import de chaque fichier
    total_stats = {"total": 0, "imported": 0, "skipped": 0, "errors": 0}
    for xml_path_str in args.xml:
        xml_path = Path(xml_path_str)
        if not xml_path.exists():
            log.warning(f"Fichier introuvable : {xml_path}")
            continue
        stats = import_xml_file(conn, xml_path, dry_run=args.dry_run)
        for k in total_stats:
            total_stats[k] += stats[k]
        log.info(f"  Résultat {xml_path.name}: {stats}")

    conn.close()

    log.info("=" * 50)
    log.info(f"MIGRATION TERMINÉE : {total_stats}")
    log.info("=" * 50)


if __name__ == "__main__":
    main()
