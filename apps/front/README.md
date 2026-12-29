# @wegofunk/front

Le front qui affiche les articles de Wegofunk : Vite, Vue 3, vue-router et TypeScript.

```bash
pnpm dev          # http://localhost:5173, avec /api redirigé vers apps/api (port 3000)
pnpm typecheck    # vue-tsc
pnpm build        # vérification des types, puis build dans dist/
```

L'API doit tourner pour que les pages s'affichent : lancer `pnpm dev` à la racine du dépôt démarre les deux.
Pour viser une autre API en développement : `API_URL=http://… pnpm dev`.

| Page | Contenu |
|---|---|
| `/` | la liste des articles, 20 par page (`?page=N`) |
| `/article/{number}` | un article : rubrique, dossier, date, chapeau, corps, tags |

⚠️ Le corps des articles est affiché tel quel avec `v-html`, sans nettoyage : voir [plans/nettoyage-html-articles.md](../../plans/nettoyage-html-articles.md).

Voir aussi l'étape 7 de [fonctionnement-et-scripts.md](../../documentation/fonctionnement-et-scripts.md).
