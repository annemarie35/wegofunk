# Wegofunk Migration — Guide complet

## Prérequis

**Aucune dépendance externe** : `sqlite3` est inclus dans Python standard (3.8+).

---

## 1. Lancer la migration

### Un seul fichier
```bash
python migrate_wegofunk.py --xml ../../../data/backup_01-01-2012_31-12-2012.xml
```

### Tous les fichiers XML d'un coup (ordre chronologique recommandé)
```bash
python migrate_wegofunk.py --xml backup_*.xml
```

### Choisir le nom de la base (défaut : `wegofunk.db`)
```bash
python migrate_wegofunk.py --xml backup_*.xml --db /chemin/vers/wegofunk.db
```

### Dry-run (simulation sans écriture)
```bash
python migrate_wegofunk.py --xml backup_*.xml --dry-run
```

Le script est **idempotent** : relancer sur le même fichier ne crée pas de doublons
(ON CONFLICT sur `wmaker_post_id`).

---

## 2. Résultats sur l'export 2012

| Donnée | Résultat |
|---|---|
| Articles importés | 463 (386 publiés + 77 privés) |
| Catégories | 74 (avec hiérarchie parent/enfant) |
| Auteurs | 19 uniques |
| Images référencées | 492 (dont 411 covers) |
| Erreurs | 0 |

---

## 3. Télécharger les images

```bash
python scrape_images.py --db wegofunk.db --output ./public/images --workers 5

# Uniquement les images de couverture (rapide)
python scrape_images.py --db wegofunk.db --output ./public/images --only-covers

# Test limité
python scrape_images.py --db wegofunk.db --output ./public/images --limit 50
```

---

## 4. Schéma de la base

```
authors            → auteurs (slug, display_name, wmaker_id)
categories         → catégories hiérarchiques (slug, name, parent_slug)
tags               → tags (slug, name)
articles           → articles (slug, title, content_html, status, published_at...)
article_categories → relation N:N articles ↔ catégories
article_tags       → relation N:N articles ↔ tags
media              → images extraites (original_url, local_path, is_cover)
```

---

## 5. Requêtes utiles pour vérification

```sql
-- Résumé
SELECT status, COUNT(*) FROM articles GROUP BY status;

-- Articles par catégorie
SELECT c.name, COUNT(*) as nb
FROM article_categories ac
JOIN categories c ON ac.category_id = c.id
GROUP BY c.name ORDER BY nb DESC;

-- Auteurs
SELECT display_name, COUNT(a.id) as nb
FROM authors au
LEFT JOIN articles a ON a.author_id = au.id
GROUP BY display_name ORDER BY nb DESC;

-- Images à télécharger
SELECT COUNT(*) FROM media WHERE local_path IS NULL;

-- Catégories avec hiérarchie
SELECT name, parent_slug FROM categories ORDER BY parent_slug, name;
```

---

## 6. Enrichir les auteurs via l'API WMaker

Les auteurs avec un ID numérique (ex: `Auteur #138`) peuvent être enrichis :
```
GET https://api.wmaker.net/users/138
```
Puis mettre à jour :
```sql
UPDATE authors SET display_name = 'Nom Réel' WHERE wmaker_id = '138';
```

---

## 7. Prochaine étape — Next.js

Structure suggérée :

```
wegofunk-next/
├── lib/
│   └── db.ts                       # connexion SQLite (better-sqlite3)
├── app/
│   ├── page.tsx                    # home
│   ├── articles/[slug]/page.tsx    # article
│   ├── categories/[slug]/page.tsx  # catégorie
│   └── auteurs/[slug]/page.tsx     # auteur
└── public/
    └── images/                     # images scrapées
```

Librairie recommandée pour Next.js + SQLite :
```bash
npm install better-sqlite3
npm install -D @types/better-sqlite3
```
