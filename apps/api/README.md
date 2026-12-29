# @wegofunk/api

L'API qui sert les articles de Wegofunk, à partir de la base PostgreSQL reconstituée (schéma `wmaker`, voir [migration-scripts/to-postgres](../../migration-scripts/to-postgres/README.md)).

- **hapi** 21 pour le serveur, **`pg`** pour la base, **`close-with-grace`** pour l'arrêt propre.
- **TypeScript exécuté directement par Node** (type stripping) : pas de compilation, pas de `dist/`. Il faut Node.js 24 ou plus récent.

## Prérequis

1. La base PostgreSQL démarrée et chargée : `docker compose up -d`, puis le chargement de `data/postgres/wegofunk.sql` (voir l'étape 6 de [fonctionnement-et-scripts.md](../../documentation/fonctionnement-et-scripts.md)).
2. `DATABASE_URL` dans `.envrc`, à la racine du dépôt, chargé par direnv :

```bash
export DATABASE_URL="postgresql://wegofunk:${POSTGRES_PASSWORD}@localhost:5433/wegofunk"
```

| Variable | Rôle | Par défaut |
|---|---|---|
| `DATABASE_URL` | connexion à la base | **obligatoire** |
| `API_PORT` | port d'écoute | `3000` |
| `API_HOST` | adresse d'écoute | `127.0.0.1` : accessible seulement depuis la machine |

## Commandes

À lancer dans `apps/api`, ou depuis la racine avec `pnpm --filter @wegofunk/api <commande>` :

```bash
pnpm dev          # node --watch : redémarre à chaque modification
pnpm start        # sans rechargement
pnpm test         # node:test, sans base de données
pnpm typecheck    # tsc --noEmit
```

`pnpm dev` à la racine du dépôt lance l'API et le front ensemble.

## Les routes

Toutes en lecture seule, en JSON.

| Route | Réponse |
|---|---|
| `GET /api/health` | `{ "status": "ok" }` |
| `GET /api/articles?page=N` | `{ items, page, pageSize, total }` : 20 articles par page, du plus récent au plus ancien |
| `GET /api/articles/{number}` | un article complet : métadonnées, rubrique, dossier, tags et corps HTML (`bodyHtml`) |

| Cas | Code |
|---|---|
| `page` ou `number` qui n'est pas un entier positif | `400` |
| article inconnu, non publié, ou brève | `404` |

Exemples :

```bash
curl localhost:3000/api/articles?page=2
curl localhost:3000/api/articles/4171      # Les mille vies de Melvin
```

Seuls les articles et les liens **publiés** du site principal sont servis (`status = 'publie'`, `type IN ('article', 'lien')`). Les brèves ont leur propre numérotation et une autre adresse (`/notes/…_b<id>.html`) : elles viendront plus tard.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `src/main.ts` | point d'entrée : lit la configuration, crée le pool `pg`, démarre le serveur, gère l'arrêt |
| `src/config.ts` | lecture et contrôle des variables d'environnement |
| `src/server.ts` | le serveur hapi et ses routes. Il ne connaît pas la base : le dépôt d'articles lui est passé en paramètre |
| `src/articles.ts` | les requêtes SQL sur la vue `wmaker.article` |
| `test/server.test.ts` | les tests des routes, avec `server.inject` et un faux dépôt d'articles |

Comme le serveur reçoit le dépôt d'articles en paramètre, les tests n'ont besoin ni de base ni de port réseau.

## Règles de code

Le TypeScript doit rester compatible avec le type stripping de Node :
- `import type` pour les imports de types ;
- extension `.ts` dans les imports (`./articles.ts`) ;
- pas d'`enum`, de `namespace` ni de propriétés de paramètres de constructeur (`tsconfig.json` active `erasableSyntaxOnly`).

## Sécurité

- Les requêtes SQL sont **paramétrées** (`$1`, `$2`) : aucune valeur reçue n'est insérée dans le texte SQL.
- `page` et `number` sont contrôlés avant tout accès à la base.
- **`bodyHtml` n'est pas nettoyé** : c'est le HTML d'origine de Wmaker, avec des scripts tiers et d'anciens lecteurs Flash. C'est un choix provisoire, à revoir avant toute mise en ligne : voir [plans/nettoyage-html-articles.md](../../plans/nettoyage-html-articles.md).
