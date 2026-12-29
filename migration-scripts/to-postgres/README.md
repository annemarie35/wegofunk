# Reconstituer la base Wmaker dans PostgreSQL

Ces scripts recréent une copie locale de la base de wegofunk.com, organisée comme celle de Wmaker. Elle rassemble :
- les réponses de l'API Wmaker (articles, rubriques et dossiers, paragraphes, commentaires, tags, galeries, membres) ;
- les sauvegardes XML, y compris celles des blogs, qui sont absents de l'API.

Le schéma et la façon dont il a été déduit sont décrits dans [schema-base.md](../../documentation/wmaker-legacy-analysis/schema-base.md).

## Le principe

```
data/from-api-wmaker/*.json ─┐
                             ├─► build-sql.mjs ─► data/postgres/wegofunk.sql ─► psql ─► PostgreSQL (Docker)
data/xml-backups/*.xml ──────┘
```

- **`build-sql.mjs`** ne se connecte à aucune base et ne fait aucun appel réseau : il lit les fichiers locaux et écrit un fichier SQL.
- **Le fichier SQL** recrée tout le schéma `wmaker` dans une seule transaction. On peut le recharger autant de fois qu'on veut, sans doublons. À la moindre erreur, tout est annulé.

| Fichier | Rôle |
|---|---|
| `schema.sql` | les tables et les vues du schéma `wmaker` |
| `lib.mjs` | les fonctions qui transforment les données de l'API et du XML en lignes SQL |
| `build-sql.mjs` | le script à lancer : il lit les sources et écrit le fichier SQL |
| `lib.test.mjs` | les tests (vitest) |
| `../../docker-compose.yml` | le serveur PostgreSQL local |

## Prérequis

| Outil | Pourquoi | Vérifier |
|---|---|---|
| **Node.js** 20 ou plus récent | lancer `build-sql.mjs` et les tests | `node --version` |
| **Dépendances npm** | `fast-xml-parser` (lecture du XML) et `vitest` (tests) | `npm install`, à la racine du dépôt |
| **Docker**, avec Colima (ou Docker Desktop) | faire tourner PostgreSQL 17 | `colima status`, puis `docker version` |
| **direnv** (facultatif) | charger `POSTGRES_PASSWORD` automatiquement | `direnv version` |

Pas besoin d'installer PostgreSQL sur la machine : `psql` est utilisé depuis le conteneur.

### Les données sources

Elles sont dans `data/`, qui n'est pas versionné. Un fichier absent est signalé puis ignoré, sans erreur.

| Source | Chemin | Obtenu par |
|---|---|---|
| Articles | `data/from-api-wmaker/posts/post-getAll-full.json` | `migration-scripts/fetch-api/fetch_all_posts.py` |
| Paragraphes | `data/from-api-wmaker/posts/paragraph-getAll.json` | `migration-scripts/fetch-article.js` (un seul article pour l'instant) |
| Comptes de la rédaction | `data/from-api-wmaker/posts/authors.json` | l'API |
| Rubriques et dossiers | `data/from-api-wmaker/rubriques-sections/sections-getAll.json` | l'API (`section.getAll`) |
| Commentaires | `data/from-api-wmaker/comments/comment-getAll-full.json` | `fetch_all_comments.py` |
| Tags | `data/from-api-wmaker/tags/tag-getAll-full.json` | `fetch_all_tags.py` |
| Galeries | `data/from-api-wmaker/galery.getAll.json` | l'API (`galery.getAll`) |
| Membres | `data/scripts/users/user-getAll-full.json` | `fetch_all_users.py` |
| Sauvegardes XML | `data/xml-backups/*.xml` (tous les fichiers du dossier) | l'administration Wmaker, rubrique « backup » |

### Le mot de passe de la base

`docker-compose.yml` lit le mot de passe dans la variable `POSTGRES_PASSWORD`. Elle se définit dans `.envrc`, qui n'est pas versionné. Le modèle est dans `.envrc.example`.

```bash
echo "export POSTGRES_PASSWORD=\"$(openssl rand -hex 16)\"" >> .envrc
direnv allow        # ou, sans direnv : source .envrc
```

## Les étapes

Toutes les commandes se lancent depuis la racine du dépôt.

### 1. Lancer les tests (facultatif)

```bash
npx vitest run migration-scripts/to-postgres
```

Ils n'ont pas besoin des données de `data/`.

### 2. Générer le fichier SQL

```bash
node migration-scripts/to-postgres/build-sql.mjs
```

- Le fichier est écrit dans `data/postgres/wegofunk.sql`. On peut donner un autre chemin en argument : `node migration-scripts/to-postgres/build-sql.mjs /chemin/vers/fichier.sql`.
- Le script affiche le nombre de lignes de chaque table. Ça prend quelques secondes.
- Quand deux exports XML couvrent la même période, c'est l'export le plus récent qui l'emporte. La date utilisée est celle de l'export, inscrite dans le fichier.

À relancer après chaque nouvelle collecte (API ou XML).

### 3. Démarrer PostgreSQL

```bash
colima start        # si Colima est arrêté
docker compose up -d
```

- Au premier lancement, Docker télécharge l'image `postgres:17` (environ 150 Mo) et crée la base `wegofunk`.
- Le serveur écoute sur `127.0.0.1:5433`, accessible seulement depuis la machine. Le port 5433 évite un conflit avec un PostgreSQL installé autrement.
- Les données sont gardées dans le volume Docker `wegofunk_pgdata`.

Le serveur est prêt quand `docker compose ps` affiche `healthy`.

### 4. Charger les données

```bash
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U wegofunk -d wegofunk < data/postgres/wegofunk.sql
```

Au premier chargement, le message `NOTICE: schema "wmaker" does not exist, skipping` est normal.

### 5. Vérifier

```bash
docker compose exec db psql -U wegofunk -d wegofunk
```

```sql
SET search_path = wmaker;

-- Le nombre de lignes des principales tables
SELECT 'post' AS t, count(*) FROM post
UNION ALL SELECT 'comment', count(*) FROM comment
UNION ALL SELECT 'xml_item', count(*) FROM xml_item;

-- Un article complet
SELECT number, title, section_title, folder_title, tags, length(body_html)
FROM article WHERE number = 4171;
```

## Se connecter avec un autre outil

| Paramètre | Valeur |
|---|---|
| Hôte | `localhost` |
| Port | `5433` |
| Base | `wegofunk` |
| Utilisateur | `wegofunk` |
| Mot de passe | `POSTGRES_PASSWORD`, dans `.envrc` |
| Schéma | `wmaker` |

## Ce que contient la base

| Objet | Contenu |
|---|---|
| `site` | le site principal et les blogs (`main`, `lemangedisque`, `mys35`…) |
| `section` | les rubriques **et** les dossiers, avec leur hiérarchie |
| `post` | les articles, brèves et liens, avec leurs deux identifiants (`id` interne et `number` de l'URL) |
| `paragraph` | le corps des articles, paragraphe par paragraphe, avec les formats des photos |
| `comment` | les commentaires de l'API |
| `tag_link` | les tags, liés à un objet par son type et son id |
| `gallery` | les galeries de photos |
| `admin_account` | les comptes de la rédaction (liste partielle) |
| `member` | les membres inscrits |
| `xml_item`, `xml_category`, `xml_comment` | les sauvegardes XML, blogs compris |
| vue `article` | un article complet : métadonnées de l'API, corps du XML, tags, rubrique et dossier |
| vue `post_without_section` | les articles dont la rubrique est inconnue |
| vue `duplicate_post_number` | les numéros partagés par une brève et un article. Sans conséquence sur les URL : une brève a pour adresse `/notes/<titre>_b<id>.html` |

## Arrêter ou tout effacer

```bash
docker compose down        # arrête le serveur, les données restent dans le volume
docker compose down -v     # arrête le serveur et efface les données
```

Pour repartir d'une base propre sans effacer le volume, il suffit de recharger le fichier SQL (étape 4).

## En cas de problème

| Symptôme | Cause et solution |
|---|---|
| `required variable POSTGRES_PASSWORD is missing a value` | La variable n'est pas chargée : `direnv allow` ou `source .envrc`. Toutes les commandes `docker compose` en ont besoin, même `ps` et `down` |
| `password authentication failed` après un changement de mot de passe | Le mot de passe n'est lu qu'à la création du volume. Remettre l'ancien, ou effacer le volume (`docker compose down -v`) puis recharger les données |
| `Cannot connect to the Docker daemon` | Colima n'est pas démarré : `colima start` |
| `port is already allocated` | Le port 5433 est déjà pris : changer `127.0.0.1:5433` dans `docker-compose.yml` |
| `⚠️ absent, ignoré : …` au moment de générer le fichier | Un fichier source manque dans `data/` : relancer la collecte correspondante, ou l'ignorer si c'est voulu |

## Limites connues

- **3 723 articles sur 3 901 ont leur corps complet**, venu du XML. 178 articles restent sans corps : les 74 brèves, que Wmaker n'inclut pas dans ses exports XML, 28 liens, qui n'ont sans doute qu'une adresse, et 76 articles. Parmi ces 178, 68 figurent dans les exports, mais sans contenu. Pour les brèves, il faudra passer par l'API (`paragraph.getAll`).
- **Les paragraphes séparés ne sont connus que pour un seul article** (« Les mille vies de Melvin »).
- **Le champ `author` est souvent vide** : seul `post.get` le donne, article par article.
- **Pas de sauvegarde XML** pour les blogs Paris Funk Orchestra et Hocus Pocus.
- Les pièces jointes et les photos des galeries ne sont pas encore importées.

## Données personnelles

`data/postgres/wegofunk.sql` et la base contiennent des données personnelles : les e-mails des commentateurs et les fiches des membres. Ils ne doivent jamais être publiés ni commités. Le fichier est dans `data/`, que Git ignore. Les adresses IP des commentateurs, présentes dans les sauvegardes XML, ne sont pas importées.
