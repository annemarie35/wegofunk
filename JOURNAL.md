# JOURNAL — Migration de Wegofunk

Historique de ce qui a été fait pour sortir wegofunk.com de la plateforme Wmaker.
Reconstitué le 2026-12-29 à partir des fichiers du dépôt, de l'historique Git et des journaux `activity/`.

> Les fichiers cités sous `data/` ne sont pas versionnés (`.gitignore`) : ils contiennent les données brutes, dont des données personnelles.

---

## Septembre 2024 — Premiers exports et premières questions

- Téléchargement des premières sauvegardes XML depuis l'administration Wmaker :
  - `backup_01-01-2001_31-12-2004.xml`
  - `backup_01-01-2012_31-12-2012.xml`
  - `backup_21-09-2013_21-09-2024- breve.xml` (les brèves)
  - `backup_21-09-2023_21-09-2024.xml`
- Première analyse (`first-tests/first analysis/analyse.md`), chiffres relevés dans l'administration :
  - 3 634 articles listés, dont 1 407 en attente ;
  - 9 438 549 lectures au total.
- Découpage de quelques articles XML pour en étudier la structure (`first-tests/first analysis/TranformXml/`) : une chronique (Sharon Jones), une interview (Poets of Rhythm).
- Découverte de l'API Wmaker (https://api.wmaker.net/) et prise de contact avec son créateur.
- Données à récupérer, notées à ce moment-là : la liste des inscrits à la newsletter, les brèves, les images.

## Octobre 2025 — Prototype d'archive consultable

Dossier `first-tests/xml-to-files/`.

- `xml_to_json_converter.py` : conversion des exports XML en JSON structuré.
- `data_analyzer.py` : statistiques sur le contenu.
- `archive_generator.py` et `archive_generator_enhanced.py` : génération d'une archive HTML en une seule page, avec recherche et filtres par année et par catégorie.
- Résultat : 702 articles (2010-2012), 74 catégories (`wegofunk_archive.html`, `wegofunk_archive_enhanced.html`).
- `migration_strategy.md` : premier tour d'horizon des options (Gatsby, Next.js, application React et Node). Ces options n'ont pas été retenues.

## 2026-03-04 — Lancement du dépôt, collecte via l'API et le XML

### Cadrage
- Création du dépôt Git, du `README.md` (le constat et les options) et de l'`ABOUT.md` (la présentation de Wegofunk).
- Trois options identifiées : aspirer le site, utiliser l'API Wmaker, utiliser les exports XML.
- **Choix : combiner l'API et les exports XML** pour récupérer un maximum de données et de métadonnées. L'aspiration a été écartée, d'autant que la copie de 2012 sur funk.free.fr a disparu.
- Notes d'apprentissage sur Claude Code (`documentation/claude-learning/`).

### Exports XML
- Nouveaux exports : 2010 (476 articles), 2011 (452 articles), 2012 à 2026 (506 articles), ainsi que les blogs de Michel et de mys35 (`data/xml-backups/`, liste dans `backups-xml-list.md`).
- Analyse de l'export 2012 (`data/xml-backups/analyse_backup_2012.md`) :
  - **format WordPress WXR 1.0** ;
  - 463 items, dont 386 publiés et 77 privés ;
  - une cinquantaine de catégories hiérarchiques.

### Du XML vers une base de données
- Scripts `migration-scripts/from-xml-to-db/sqlite/` et `pg/` (`migrate_wegofunk.py`, `scrape_images.py`).
- Import idempotent : il ne crée pas de doublons sur `wmaker_post_id`.
- Résultat sur 2012 (SQLite) : 463 articles, 74 catégories, 19 auteurs, 492 images référencées (dont 411 couvertures), 0 erreur.

### Collecte via l'API (`data/from-api-wmaker/`)
| Méthode | Résultat |
|---|---|
| `post.getAll` (40 pages de 100) | 4 021 articles, 3 901 identifiants uniques |
| extraction | 32 propriétaires (`owner`), 25 dossiers (`folder_id`) |
| `tag.getAll` (27 pages) | 2 716 tags |
| `comment.getAll` | commentaires (1 416 annoncés dans l'admin) |
| `user.getAll` | utilisateurs inscrits |
| `section.getAll` | rubriques |
| `galery.getAll` | 47 galeries (390 photos annoncées dans l'admin) |

Exports CSV récupérés dans l'administration : les abonnés à la newsletter, les articles par dossier, le formulaire 2839.

### Documentation de la structure des données (`documentation/wmaker-legacy-analysis/`)
- `posts.md` : champs de `post.getAll` et `post.get`, et correspondance avec le XML.
  - `post.getAll` ne contient que le premier paragraphe ;
  - l'auteur et les tags s'obtiennent avec `post.get` ;
  - les paragraphes s'obtiennent avec `paragraph.getAll` ;
  - les pièces jointes s'obtiennent avec `post.getPJ` ;
  - `number` est le numéro d'article visible dans l'URL (`…_a2788.html`).
- `comments.md` : structure XML et API. `comment_parent` pointe vers l'identifiant de l'article, qu'on retrouve dans l'URL du back-office.
- `photos.md` : où trouver les illustrations d'articles et les galeries.
- `sections.md` : hiérarchie des rubriques (une rubrique racine a `parent_id = 0`).
- `users.md` : champs utilisateurs. Ce ne sont pas les membres de l'équipe de rédaction.
- `blogs.md` : sauvegarde possible des blogs ; les galeries de photos seront à récupérer à la main.
- `notes.ms` : les brèves sont de type `note` et sont accessibles par l'API.

## 2026-03-06 — Reconstitution complète d'un article

- Ajout de Node.js au projet, avec `fast-xml-parser` et `vitest`.
- `migration-scripts/wm-api.js` : client minimal de l'API Wmaker. Il signe les appels : `api_sig = md5(secret + clé + méthode)`.
- `migration-scripts/fetch-article.js` : récupère `post.get` et `paragraph.getAll` pour un article donné.
- `data/article-reconstruction/reconstruct.js`, avec des tests : il fusionne 4 sources (`post-get.json`, `paragraph-get.json`, `paragraph-getAll.json` et l'export XML 2011).
- Résultat : `article-59091081.json` (« Les mille vies de Melvin », interview, 2011), avec :
  - 7 paragraphes, leur HTML et leurs photos en 14 formats ;
  - 7 tags fusionnés et dédoublonnés ;
  - la vidéo YouTube intégrée ;
  - la source de chaque champ (`_sources`).
- Reste à faire : vérifier à la main que l'article reconstruit est le plus complet possible, et faire évoluer le test en conséquence.

## 2026-12-29 — Remise à plat et choix de la cible

- Commit du travail resté hors de Git (documentation, journaux, scripts et premiers tests).
- `.gitignore` complété : les exports XML bruts (`backup_*.xml`), les bases (`*.db`) et le JSON structuré ne sont pas versionnés, car ils contiennent des e-mails de commentateurs.
- Orientation proposée : un **site statique** dont le contenu est en Markdown (un fichier par article), généré avec Astro ou Eleventy et hébergé gratuitement, avec des redirections depuis les anciennes URL `…_aNNNN.html`. L'idée est de n'avoir aucun serveur à maintenir.
- Piste à tester : comme les exports sont au format WXR, des outils existants (par exemple `wordpress-export-to-markdown`) pourraient faire une grande partie de la conversion.
- Rangement des scripts : tous les scripts sont désormais dans `migration-scripts/`, et seules les données restent dans `data/`.
  - `fetch_all_*.py` passe de `data/from-api-wmaker/` à `migration-scripts/fetch-api/` ;
  - `reconstruct.js` et ses tests passent de `data/article-reconstruction/` à `migration-scripts/article-reconstruction/` ;
  - `wp-to-json.mjs` passe de `data/xml-backups/` à `migration-scripts/xml/`.
- Chemins corrigés : ils sont calculés depuis l'emplacement du script, et ne visent plus l'ancien dossier `data/api-wmaker-analysis/`.
- Documentation du fonctionnement et des scripts à lancer : `documentation/fonctionnement-et-scripts.md`.

## 2026-12-29 — Reconstitution de la base Wmaker dans PostgreSQL

- Le code serveur et la base de Wmaker ne sont pas accessibles : seule une demande à Wmaker pourrait les obtenir. On reconstitue donc la base à partir de ce qu'on a.
- `documentation/wmaker-legacy-analysis/schema-base.md` : le schéma déduit de l'API, du XML et des CSV, avec un niveau de confiance pour chaque relation. Ce qu'on y apprend :
  - les rubriques et les dossiers sont une seule table ;
  - les commentaires et les tags visent des objets de plusieurs types (article, galerie…) ;
  - les comptes de la rédaction (`owner`) ne sont pas dans `user.getAll` ;
  - les brèves ont leur propre numérotation, distincte de celle des articles.
- `migration-scripts/to-postgres/` : `build-sql.mjs` écrit `data/postgres/wegofunk.sql` à partir des fichiers locaux, sans dépendance de plus, avec ses tests vitest.
- `docker-compose.yml` : PostgreSQL 17 sur `127.0.0.1:5433`, avec le mot de passe dans `.envrc` (`POSTGRES_PASSWORD`).
- Premier chargement : 3 901 articles, 74 rubriques, 1 418 commentaires, 2 635 tags, 1 572 articles XML (dont 218 pour les blogs Le Mange Disque et Dj Mys 35). Seuls 1 345 articles ont leur corps complet : il manque les exports XML de 2001 à 2009.
- Ajout des exports XML de 2001 à 2009, de 2013, et de 2014 à 2026, ainsi qu'une nouvelle version de 2010, 2011 et 2012. Quand deux exports se recoupent, `build-sql.mjs` garde le plus récent.
- Second chargement : 4 009 articles XML (3 791 pour le site principal) et 1 484 commentaires XML. **3 723 articles sur 3 901 ont maintenant leur corps complet.** Il reste 178 articles sans corps : les 74 brèves, absentes des exports XML, 28 liens et 76 articles.

## 2026-12-29 — Workspace pnpm, API hapi et front Vue

- Le dépôt passe de npm à un **workspace pnpm** (`pnpm-workspace.yaml`, `apps/*`). `package-lock.json` est remplacé par `pnpm-lock.yaml`.
- `apps/api` : API **hapi** en TypeScript, exécuté directement par Node 26 (type stripping, sans compilation). Elle lit la vue `wmaker.article` et sert la liste paginée des articles publiés et chaque article par son numéro. Tests avec `node:test` et `server.inject`.
- `apps/front` : **Vite + Vue 3 + vue-router**, en TypeScript. Deux pages : la liste des articles et un article. En développement, Vite redirige `/api` vers l'API.
- Premier essai sur la vraie base : 2 418 articles et liens publiés servis.
- **Le HTML des articles est affiché tel quel**, pour l'instant. Il contient 20 scripts tiers, 10 attributs `on…` et 1 019 anciens lecteurs Flash. L'analyse et les options sont dans `plans/nettoyage-html-articles.md`.
- Le travail est sur la branche `feat/pnpm-workspace-front-api`.

## 2026-12-29 — Design du front, revue de code et pull request

- **Design** : trois essais. Une version sombre inspirée de sentry.io/pricing, jugée trop foncée. Puis des couleurs claires années 70. Puis la version retenue, avec la **palette de la bannière historique** de Wegofunk : gris galerie, blanc, noir, ambre, rouge, bordeaux, violet et brun olive.
  - Ce qui vient de l'inspiration Sentry : des contours épais, des ombres dures décalées et des boutons en pilule.
  - Le logo est en **Shrikhand**, avec une ombre en couches. Le texte est en **Bricolage Grotesque**. Les deux polices sont servies par le site lui-même (Fontsource, licence SIL OFL), sans appel à Google Fonts.
  - Sous l'en-tête, une **ligne de rubriques colorées** reprend le bas de la bannière : les neuf grandes rubriques, pas encore cliquables.
  - L'icône de l'onglet est maintenant un **disque vinyle**. Elle remplace le logo de Vite, qu'on pouvait confondre avec celui de Sentry.
- **Découverte dans la base** : `parent_id = 0` désigne une rubrique racine, et `parent_id = -1` un **dossier** (Disco, James Brown, P FUNK…). Aucun article publié n'a un dossier comme rubrique. `schema-base.md` est mis à jour.
- **Revue de code** (`/code-review`) : six problèmes signalés, cinq corrigés.
  - L'API ne plante plus quand une connexion PostgreSQL est coupée. Le pool est maintenant dans `src/db.ts`.
  - Les articles sans numéro sont écartés.
  - Les réponses périmées sont ignorées quand on change vite d'article ou de page.
  - Le titre de l'onglet suit la page affichée.
  - Le sixième, le HTML affiché tel quel, reste en l'état, par choix (voir `plans/nettoyage-html-articles.md`).
- **Tests** : 13 tests pour l'API, 42 pour `migration-scripts/`. La vérification des types et le build du front passent.
- **Pull request n° 1** ouverte : https://github.com/annemarie35/wegofunk/pull/1 (`feat/pnpm-workspace-front-api` vers `main`).

---

## Points d'attention

- **Secrets** : la clé d'API et les signatures de méthodes sont dans `.envrc` (chargé par direnv, ignoré par Git). Le modèle sans valeurs est `.envrc.example`. Le 2026-12-29, elles ont été retirées de `wm-api.js` et des scripts `fetch_all_*.py` (aujourd'hui dans `migration-scripts/fetch-api/`), qui les lisent désormais dans l'environnement.
- **Données personnelles (RGPD)** : les abonnés à la newsletter, les e-mails et adresses IP des commentateurs, les utilisateurs et les réponses aux formulaires. Rien de tout cela ne doit être publié.
- **Médias** : les images et les sons sont hébergés chez Wmaker. Il faut les télécharger avant la fermeture.

## Reste à faire

- [x] Exporter en XML les années manquantes : fait le 2026-12-29, les exports couvrent désormais 2001 à 2026.
- [ ] Récupérer le contenu des 74 brèves par l'API (`paragraph.getAll`), puisqu'elles ne sont pas dans les exports XML.
- [ ] Télécharger tous les médias (images, sons, galeries).
- [ ] Faire une copie HTML complète du site, comme filet de sécurité.
- [ ] Sauvegarder les blogs et les formulaires.
- [ ] Nettoyer le HTML des articles et convertir les lecteurs Flash (voir `plans/nettoyage-html-articles.md`).
- [ ] Servir les brèves dans l'API et le front (`/notes/…_b<id>.html`).
- [ ] Rendre les rubriques cliquables : une page par rubrique dans l'API et le front.
- [ ] Ajouter des tests au front (liste, article, réponses périmées).
- [ ] Choisir le format cible d'un article (Markdown et ses métadonnées).
- [ ] Appliquer la reconstitution à tous les articles.
- [ ] Générer le site statique et mettre en place les redirections.
- [ ] Basculer le nom de domaine et résilier Wmaker.
