# Fonctionnement du projet et scripts à lancer

Ce document explique comment les données de wegofunk.com sont récupérées depuis Wmaker, et quels scripts lancer, dans quel ordre.
Pour l'historique de ce qui a été fait, voir [JOURNAL.md](../JOURNAL.md).

---

## 1. Vue d'ensemble

Les données viennent de deux sources, qui se complètent :

| Source | Comment l'obtenir | Ce qu'elle apporte | Ses limites |
|---|---|---|---|
| **Exports XML** | Administration Wmaker, rubrique « backup ». Le fichier arrive dans [Mes documents](https://www.wegofunk.com/admin/mydocs/) | Format WordPress (WXR 1.0) : articles avec leur HTML rendu, catégories, commentaires, statut | Un export par période. Il manque des métadonnées (tags, auteur affiché…) |
| **API Wmaker** | `https://www.wegofunk.com/api/`, avec une clé et une signature ([documentation](https://api.wmaker.net/)) | Tags, auteurs, paragraphes un par un, photos en plusieurs formats, pièces jointes | Il faut plusieurs appels pour reconstituer un article |

Le chemin des données :

```
Exports XML ──┐
              ├──► reconstitution d'un article (JSON) ──► site cible (à construire)
API Wmaker ───┘
      └──► base SQLite / Postgres (outil d'exploration)

API Wmaker + exports XML ──► base PostgreSQL reconstituée (schéma `wmaker`, dans Docker)
```

## 2. Organisation des dossiers

| Dossier | Contenu | Versionné ? |
|---|---|---|
| `apps/api/` | L'API hapi (TypeScript) qui sert les articles de la base PostgreSQL | oui |
| `apps/front/` | Le front Vite + Vue 3 (TypeScript) qui affiche les articles | oui |
| `plans/` | Les plans de travail : aspiration du site, nettoyage du HTML… | oui |
| `migration-scripts/` | Tous les scripts : `fetch-api/` (collecte via l'API), `article-reconstruction/`, `xml/`, `from-xml-to-db/`, `to-postgres/`, le client `wm-api.js` | oui |
| `first-tests/` | Les premiers essais : découpage du XML, prototype d'archive HTML | oui (sauf les exports XML bruts) |
| `documentation/wmaker-legacy-analysis/` | La structure des données Wmaker (articles, commentaires, photos, utilisateurs…) | oui |
| `activity/` | Le journal de chaque session de travail | oui |
| `data/` | **Toutes les données brutes** : exports XML, réponses de l'API, CSV, reconstitution d'articles | **non** (données personnelles) |

Les scripts sont dans `migration-scripts/` et les données dans `data/`. Les chemins sont calculés à partir de l'emplacement du script : on peut lancer chaque script depuis n'importe quel dossier.

## 3. Préparer l'environnement (une seule fois)

### Prérequis
- **Node.js** 24 ou plus récent : `apps/api` est en TypeScript exécuté directement par Node (type stripping), sans compilation
- **pnpm** : le dépôt est un workspace pnpm (`pnpm-workspace.yaml`), avec `apps/*` comme paquets
- **Docker** (avec Colima), pour la base PostgreSQL locale
- **Python** 3.8 ou plus récent, avec `requests` (et `psycopg2-binary` pour Postgres)
- **direnv**, pour charger les secrets automatiquement

### Installation
```bash
pnpm install                    # toutes les dépendances : racine (fast-xml-parser, vitest), apps/api et apps/front
pip install requests            # pour les scripts Python qui appellent l'API
```

### Les secrets de l'API
Les identifiants de l'API ne sont jamais dans le code : ils sont dans `.envrc`, un fichier ignoré par Git.

```bash
cp .envrc.example .envrc        # puis remplir les valeurs
direnv allow                    # à lancer dans un terminal ordinaire, hors de Claude Code
```

| Variable | Rôle |
|---|---|
| `WM_API_URL` | L'adresse de l'API (par défaut `https://www.wegofunk.com/api/`) |
| `WM_API_KEY` | La clé d'API (**obligatoire**) |
| `WM_API_SECRET` | Le secret, qui permet de calculer la signature de **n'importe quelle** méthode |
| `WM_API_SIG_<MÉTHODE>` | La signature déjà calculée d'une méthode. Exemple : `WM_API_SIG_POST_GETALL` pour `post.getAll` |
| `POSTGRES_PASSWORD` | Le mot de passe de la base PostgreSQL locale lancée par `docker-compose.yml` (étape 6) |

Chaque appel est signé : `api_sig = md5(WM_API_SECRET + WM_API_KEY + méthode)`.
Seules les signatures de `post.getAll`, `tag.getAll`, `comment.getAll` et `user.getAll` sont connues pour l'instant. Pour les autres (`post.get`, `paragraph.getAll`, `post.getPJ`…), il faut renseigner `WM_API_SECRET`.

Sans direnv, on peut charger les variables à la main dans le terminal : `source .envrc`.

## 4. Les scripts, dans l'ordre

### Étape 1 — Récupérer les listes complètes via l'API

Scripts Python dans `migration-scripts/fetch-api/`. Ils parcourent les pages de 100 résultats et écrivent dans `data/from-api-wmaker/`.

```bash
python migration-scripts/fetch-api/fetch_all_posts.py     # post.getAll, pages 1 à 40   → posts/post-getAll-full.json
python migration-scripts/fetch-api/fetch_all_tags.py      # tag.getAll, pages 1 à 27    → tags/tag-getAll-full.json
python migration-scripts/fetch-api/fetch_all_comments.py  # comment.getAll, pages 1 à 15 → comments/comment-getAll-full.json
python migration-scripts/fetch-api/fetch_all_users.py     # user.getAll, pages 1 à 9    → users/user-getAll-full.json
```

⚠️ Relancer un script **écrase** le fichier JSON existant. Le nombre de pages est écrit en dur dans chaque script (`END_PAGE`).

### Étape 2 — Extraire des listes de référence

Scripts dans `migration-scripts/`. Ils lisent `data/from-api-wmaker/posts/post-getAll-full.json` et écrivent leurs CSV dans le même dossier.

```bash
python migration-scripts/extract_ids_from_all_posts.py         # ids.csv : identifiants uniques des articles
python migration-scripts/extract_owners_from_all_posts.py      # owners.csv : comptes ayant créé des articles
python migration-scripts/extract_folder_ids_from_all_posts.py  # folder_ids.csv : dossiers
```

⚠️ Ils **écrasent** les CSV existants. Par exemple, la note écrite à la main en tête de `folder_ids.csv` serait perdue.

### Étape 3 — Récupérer le détail d'un article

```bash
node migration-scripts/fetch-article.js 59091081
```

- Le script appelle `post.get` (métadonnées, auteur, tags) et `paragraph.getAll` (tous les paragraphes, avec leurs photos).
- Il écrit le résultat dans `data/articles/<id>/post-get.json` et `data/articles/<id>/paragraph-getAll.json`.
- Il a besoin de `WM_API_SECRET`, ou bien de `WM_API_SIG_POST_GET` et `WM_API_SIG_PARAGRAPH_GETALL`.
- Les identifiants des articles publiés sont dans `data/from-api-wmaker/posts/post-ids.csv`.

`migration-scripts/wm-api.js` est le client utilisé par ce script. On peut le réutiliser ailleurs :
```js
import { callApi } from "./wm-api.js";
const tags = await callApi("tag.getAll", { page: 1, per_page: 100 });
```

### Étape 4 — Reconstituer un article complet

```bash
node migration-scripts/article-reconstruction/reconstruct.js
```

- Le script (dans `migration-scripts/article-reconstruction/`) fusionne `post-get.json`, `paragraph-getAll.json` et l'export XML de 2011, tous trois lus dans `data/article-reconstruction/`.
- Il écrit le résultat dans `data/article-reconstruction/article-59091081.json` : les métadonnées, les paragraphes ordonnés, les photos, les tags fusionnés, les vidéos intégrées et la source de chaque champ.
- Pour l'instant, l'identifiant (`59091081`) et le fichier XML sont **écrits en dur**. Il faudra les rendre paramétrables pour traiter tous les articles.

Tests :
```bash
pnpm test                       # vitest, dont migration-scripts/article-reconstruction/reconstruct.test.mjs
```
Les tests lisent les données de `data/article-reconstruction/` : ils échouent si ce dossier est absent.

### Étape 5 (exploration) — Importer les exports XML dans une base

Utile pour interroger le contenu en SQL. Ce n'est pas la cible finale.

**SQLite**, sans dépendance :
```bash
cd migration-scripts/from-xml-to-db/sqlite
python migrate_wegofunk.py --xml ../../../data/xml-backups/backup_*.xml --db wegofunk.db
python migrate_wegofunk.py --xml <fichier.xml> --dry-run                                  # simulation, sans écriture
```
L'import est idempotent : le relancer ne crée pas de doublons. Les tables créées sont `authors`, `categories`, `tags`, `articles`, `article_categories`, `article_tags` et `media`. Des requêtes de vérification sont données dans `README_migration.md`.

**Postgres** : même principe, dans `migration-scripts/from-xml-to-db/pg/`. La connexion se configure avec `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` et `DB_PASSWORD`, qu'on peut ajouter dans `.envrc`. Voir le `README_migration.md` de ce dossier.

**Télécharger les images** référencées dans la base :
```bash
python scrape_images.py --db wegofunk.db --output ./public/images --workers 5
python scrape_images.py --db wegofunk.db --output ./public/images --only-covers   # couvertures seulement
python scrape_images.py --db wegofunk.db --output ./public/images --limit 50      # essai sur 50 images
```

### Étape 6 — Reconstituer la base Wmaker dans PostgreSQL

Une copie locale de la base de Wmaker, organisée comme elle (voir le [schéma reconstitué](wmaker-legacy-analysis/schema-base.md)). Elle rassemble les réponses de l'API et les exports XML, y compris ceux des blogs.

**1. Générer le fichier SQL**, sans réseau ni connexion à la base :
```bash
node migration-scripts/to-postgres/build-sql.mjs        # → data/postgres/wegofunk.sql
```
Le script lit `data/from-api-wmaker/` et tous les XML de `data/xml-backups/`. Quand deux exports couvrent la même période, le plus récent l'emporte. Il affiche le nombre de lignes par table.

**2. Démarrer PostgreSQL** dans Docker (Colima doit tourner), avec `POSTGRES_PASSWORD` défini dans `.envrc` :
```bash
docker compose up -d                                    # postgres:17 sur 127.0.0.1:5433
```

**3. Charger le fichier** :
```bash
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U wegofunk -d wegofunk < data/postgres/wegofunk.sql
```
Le fichier recrée le schéma `wmaker` dans une transaction : on peut le recharger autant de fois qu'on veut, et une erreur annule tout.

**Se connecter** : `localhost`, port `5433`, base et utilisateur `wegofunk`, mot de passe dans `.envrc`. Ou bien `docker compose exec db psql -U wegofunk -d wegofunk`, puis `SET search_path = wmaker;`.

| Objet | Contenu |
|---|---|
| `site`, `section`, `post`, `paragraph`, `comment`, `tag_link`, `gallery`, `admin_account`, `member` | les données de l'API |
| `xml_item`, `xml_category`, `xml_comment` | les exports XML, blogs compris. Les adresses IP ne sont pas importées |
| vue `article` | un article complet : métadonnées de l'API, corps du XML, tags, rubrique et dossier |
| vues `post_without_section`, `duplicate_post_number` | les incohérences à étudier |

Tests : `npx vitest run migration-scripts/to-postgres` (ils n'ont pas besoin de `data/`).

Arrêter : `docker compose down`. Tout effacer, données comprises : `docker compose down -v`.

### Étape 7 — Servir et afficher les articles (API et front)

Deux applications dans `apps/`, qui lisent la base PostgreSQL de l'étape 6.

| Application | Technologie | Adresse en développement |
|---|---|---|
| `apps/api` | hapi 21, `pg`, TypeScript exécuté par Node | `http://127.0.0.1:3000` |
| `apps/front` | Vite, Vue 3, vue-router, TypeScript | `http://localhost:5173` |

**Prérequis** : le conteneur PostgreSQL démarré et chargé (étape 6), et `DATABASE_URL` dans `.envrc` (voir `.envrc.example`).

```bash
pnpm dev                        # lance l'API et le front en parallèle
pnpm test:apps                  # tests de chaque application (node:test pour l'API)
pnpm typecheck                  # vérification des types (tsc pour l'API, vue-tsc pour le front)
pnpm --filter @wegofunk/front build   # build du front dans apps/front/dist/
```

Le front appelle `/api/…`. En développement, Vite redirige ces appels vers l'API (`server.proxy` dans `apps/front/vite.config.ts`).

**Les routes de l'API**, en lecture seule :

| Route | Réponse |
|---|---|
| `GET /api/health` | `{ "status": "ok" }` |
| `GET /api/articles?page=N` | 20 articles publiés par page, du plus récent au plus ancien, et le total |
| `GET /api/articles/{number}` | un article complet : métadonnées, tags et corps HTML |

- Seuls les articles et les liens **publiés** du site principal sont servis. Les brèves, qui ont une autre adresse (`/notes/…_b<id>.html`), viendront plus tard.
- `page` et `number` sont contrôlés avant tout accès à la base, et les requêtes SQL sont paramétrées.
- Variables facultatives : `API_PORT` (3000 par défaut) et `API_HOST` (`127.0.0.1` par défaut, donc accessible seulement depuis la machine).

**Les pages du front** : `/` (la liste paginée, avec `?page=N`) et `/article/{number}` (un article).

⚠️ **Le corps des articles est affiché tel quel** (`v-html`), sans nettoyage : c'est un choix provisoire. Il contient des scripts tiers et d'anciens lecteurs Flash. Voir [plans/nettoyage-html-articles.md](../plans/nettoyage-html-articles.md) avant toute mise en ligne.

⚠️ **Les images viennent encore de Wmaker** (`www.wegofunk.com/photo/…`) : elles disparaîtront à la fermeture du service.

### Autres outils

| Script | Usage |
|---|---|
| `migration-scripts/xml/wp-to-json.mjs` | `node migration-scripts/xml/wp-to-json.mjs <export.xml> [dossier-sortie]` : convertit un export WXR en fichiers JSON |
| `first-tests/xml-to-files/xml_to_json_converter.py` | `python xml_to_json_converter.py backup.xml backup.json` |
| `first-tests/xml-to-files/data_analyzer.py`, `archive_generator*.py` | Prototype d'archive HTML (octobre 2025). Les noms des fichiers JSON d'entrée sont écrits en dur |
| `migration-scripts/WM_Api_Client_class.php` | Client PHP officiel de l'API Wmaker, gardé comme référence |

## 5. Points d'attention

- **Ne jamais commiter `.envrc`, ni rien de `data/`.** Les données brutes contiennent des e-mails, des adresses IP et des adresses postales (commentateurs, abonnés, utilisateurs).
- **Les médias sont chez Wmaker** : les URL `https://www.wegofunk.com/photo/…` cesseront de fonctionner à la fermeture. Il faut les télécharger tant que le site est en ligne.
- **Plusieurs identifiants pour un même article** :
  - `id` (ex. `59091081`) : l'identifiant interne, utilisé par l'API et dans l'URL du back-office `/admin/page/<id>/` ;
  - `number` (ex. `4171`) : le numéro public, dans l'URL `…_a4171.html`. C'est lui qu'il faudra garder pour les redirections.
  - Les brèves ont **leur propre numérotation** : la brève 336 et l'article 336 coexistent. Mais l'URL d'une brève utilise son `id` : `/notes/<titre>_b<id>.html`, par exemple `/notes/test-breve_b82950439.html`. Pour les redirections, il faut donc garder `number` pour les articles et les liens, et `id` pour les brèves.
