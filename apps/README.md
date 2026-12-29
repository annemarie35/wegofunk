# Les applications

Ce dossier contient les applications du workspace pnpm (déclarées dans `pnpm-workspace.yaml` à la racine). Elles servent et affichent les articles de Wegofunk à partir de la base PostgreSQL reconstituée.

| Application | Paquet | Rôle | Technologie | En développement |
|---|---|---|---|---|
| [api](api/README.md) | `@wegofunk/api` | lit la base et sert les articles en JSON | hapi 21, `pg`, TypeScript exécuté par Node | `http://127.0.0.1:3000` |
| [front](front/README.md) | `@wegofunk/front` | affiche la liste des articles et chaque article | Vite, Vue 3, vue-router, TypeScript | `http://localhost:5173` |

```
navigateur ──► front (Vite, :5173) ──/api──► api (hapi, :3000) ──► PostgreSQL (Docker, :5433, schéma wmaker)
```

En développement, Vite redirige les appels `/api/…` du front vers l'API (`server.proxy` dans `front/vite.config.ts`) : pas besoin de CORS.

## Démarrer

Depuis la racine du dépôt :

```bash
pnpm install                  # une fois
docker compose up -d          # la base, chargée au préalable (voir migration-scripts/to-postgres/README.md)
pnpm dev                      # l'API et le front en parallèle
```

Puis ouvrir http://localhost:5173.

`DATABASE_URL` doit être défini dans `.envrc` (voir `.envrc.example`).

## Commandes communes

| À la racine | Effet |
|---|---|
| `pnpm dev` | lance toutes les applications qui ont un script `dev` |
| `pnpm test:apps` | lance les tests de chaque application |
| `pnpm typecheck` | vérifie les types de chaque application |
| `pnpm --filter @wegofunk/<app> <commande>` | lance une commande dans une seule application |

`pnpm test` à la racine lance seulement les tests de `migration-scripts/` (vitest), qui ignore `apps/`.

## Ajouter une dépendance

```bash
pnpm --filter @wegofunk/api add <paquet>
pnpm --filter @wegofunk/front add -D <paquet>
```

## Ajouter une application

Créer un dossier `apps/<nom>` avec un `package.json` nommé `@wegofunk/<nom>`. pnpm le prend en compte automatiquement. Lui donner, si besoin, des scripts `dev`, `test` et `typecheck` pour qu'il soit lancé par les commandes communes.

## Avant une mise en ligne

Ces applications sont faites pour tourner en local pour l'instant :
- le corps des articles est affiché sans nettoyage : voir [plans/nettoyage-html-articles.md](../plans/nettoyage-html-articles.md) ;
- les images sont encore chargées depuis Wmaker (`www.wegofunk.com/photo/…`), qui disparaîtra ;
- les brèves ne sont pas encore servies.
