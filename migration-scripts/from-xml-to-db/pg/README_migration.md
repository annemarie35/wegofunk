# Wegofunk Migration — Guide complet

## Prérequis

```bash
pip install psycopg2-binary
```

## 1. Configurer la connexion PostgreSQL

Créer un fichier `.env` ou exporter les variables :

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=wegofunk
export DB_USER=postgres
export DB_PASSWORD=tonmotdepasse
```

Créer la base si elle n'existe pas :
```bash
createdb wegofunk
```

---

## 2. Tester en dry-run (sans écriture)

```bash
python migrate_wegofunk.py --xml backup_01-01-2012_31-12-2012.xml --dry-run
```

---

## 3. Lancer la migration

### Un seul fichier
```bash
python migrate_wegofunk.py --xml backup_01-01-2012_31-12-2012.xml
```

### Tous les fichiers XML d'un coup (ordre chronologique recommandé)
```bash
python migrate_wegofunk.py --xml backup_*.xml
```

Le script est **idempotent** : relancer sur le même fichier ne créera pas de doublons
(ON CONFLICT sur `wmaker_post_id`).

---

## 4. Télécharger les images

```bash
# Toutes les images
python scrape_images.py --output ./public/images --workers 5

# Uniquement les images de couverture (plus rapide)
python scrape_images.py --output ./public/images --only-covers

# Test limité
python scrape_images.py --output ./public/images --limit 50
```

---

## 5. Schéma de la base

```
authors           → auteurs (slug, display_name, wmaker_id)
categories        → catégories hiérarchiques (slug, name, parent_slug)
tags              → tags (slug, name)
articles          → articles (slug, title, content_html, status, published_at...)
article_categories → relation N:N articles ↔ catégories
article_tags       → relation N:N articles ↔ tags
media              → images extraites (original_url, local_path, is_cover)
```

---

## 6. Requêtes utiles pour vérification

```sql
-- Résumé de l'import
SELECT status, COUNT(*) FROM articles GROUP BY status;

-- Articles par catégorie
SELECT c.name, COUNT(*) as nb
FROM article_categories ac
JOIN categories c ON ac.category_id = c.id
GROUP BY c.name ORDER BY nb DESC;

-- Auteurs
SELECT display_name, COUNT(a.id) as nb_articles
FROM authors au
LEFT JOIN articles a ON a.author_id = au.id
GROUP BY display_name ORDER BY nb_articles DESC;

-- Images à télécharger
SELECT COUNT(*) FROM media WHERE local_path IS NULL;

-- Articles sans image
SELECT COUNT(*) FROM articles a
WHERE NOT EXISTS (SELECT 1 FROM media m WHERE m.article_id = a.id);
```

---

## 7. Prochaine étape — Next.js

Structure suggérée pour le projet Next.js :

```
wegofunk-next/
├── lib/
│   └── db.ts          # connexion PostgreSQL (pg ou prisma)
├── app/
│   ├── page.tsx                    # home
│   ├── articles/[slug]/page.tsx    # article
│   ├── categories/[slug]/page.tsx  # catégorie
│   └── auteurs/[slug]/page.tsx     # auteur
└── public/
    └── images/                     # images scrapées
```

---

## Notes sur les auteurs

Le XML contient deux champs auteur :
- `dc:creator` : nom texte (ex: `Anne-Marie-Mys35`) → utilisé en priorité
- `dc:contributor` : ID numérique WMaker (ex: `138`)

Pour enrichir les profils auteurs avec l'API WMaker :
```
GET https://api.wmaker.net/users/{id}
```
