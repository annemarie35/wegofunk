# Plan — Nettoyer le HTML du corps des articles

> Décision du 2026-12-29 : **on affiche le HTML tel quel pour l'instant** (option b), et on y reviendra.
> Ce document garde l'analyse et les options pour les prochaines sessions.

## 1. D'où vient ce HTML

Le corps d'un article est le champ `content:encoded` des sauvegardes XML de Wmaker. Il est chargé dans `wmaker.xml_item.content_html` (voir `migration-scripts/to-postgres/`), servi par la vue `wmaker.article` (`body_html`), puis par l'API (`GET /api/articles/{number}`, champ `bodyHtml`). Le front l'affiche avec `v-html`.

Wmaker l'a produit à partir de ce que la rédaction a saisi entre 2001 et 2014. On y trouve :
- la mise en page de Wmaker : `<!--PARAGRAPH -->`, `<div class="photo left">`, `<div class="texte">` ;
- tout ce que les rédacteurs ont collé dans le mode « HTML » des paragraphes : lecteurs vidéo et audio, widgets, publicités.

## 2. Pourquoi c'est un sujet

`v-html` insère le HTML sans filtre : le navigateur exécute les scripts et les attributs `on…` qu'il contient. Ce HTML n'a pas été écrit par un attaquant, mais il contient du code de sites tiers, des années 2000. Si l'un de ces domaines change de main, il pourrait faire exécuter son code sur le nouveau site.

Le risque est faible tant que le site ne sert que des archives, sans compte ni donnée sensible côté navigateur. Il augmente dès qu'il y a une partie privée (administration, connexion) sur le même domaine.

## 3. Ce que contient le HTML

Relevé du 2026-12-29 sur `data/postgres/wegofunk.sql`, avec tous les exports XML de 2001 à 2026. Ce sont des nombres d'occurrences.

| Élément | Nombre | Remarque |
|---|---|---|
| `<iframe>` | 835 | YouTube (647), wegofunk.com (41), SoundCloud (40), Amazon (34), Bandcamp (19), Vimeo (15), Dailymotion (7)… |
| `<object>` et `<embed>` | 1 019 | anciens lecteurs **Flash** (vidéos, MP3). Ils ne fonctionnent plus dans aucun navigateur |
| `<script>` | 20 | publicités Google (`show_ads.js`), widgets Amazon, ancienne API Facebook, sondage Weborama, gadget Google, un module wegofunk |
| attributs `on…=` (`onclick`, `onload`…) | 10 | |
| liens `javascript:` | 2 | |
| `<form>` | 8 | |
| images en `http://` | 151 | bloquées ou signalées par les navigateurs sur un site en HTTPS |

## 4. Les options

### (a) Nettoyer dans l'API, à la volée

Avec [`sanitize-html`](https://github.com/apostrophecms/sanitize-html), dans `apps/api`, au moment de servir `bodyHtml`.
- On garde : les balises de texte, les titres, les listes, les liens (`http`, `https`, `mailto`), les images, les classes de Wmaker (`photo`, `texte`, `left`, `right`…).
- On garde les iframes, mais seulement vers une liste de domaines : `www.youtube.com`, `player.vimeo.com`, `www.dailymotion.com`, `w.soundcloud.com`, `bandcamp.com`.
- On retire : `<script>`, `<object>`, `<embed>`, `<form>`, les attributs `on…`, les liens `javascript:`, les styles en ligne si besoin.
- Avantages : la base reste une copie fidèle de Wmaker, et on peut changer les règles sans tout recharger.
- Inconvénient : le nettoyage est refait à chaque requête (un cache réglerait ça).

### (b) Afficher tel quel — **choix actuel**

Rien à faire, mais les scripts tiers s'exécutent, et les lecteurs Flash restent des cadres vides.

### (c) Nettoyer une fois pour toutes dans la base

Dans `migration-scripts/to-postgres/build-sql.mjs`, avec une colonne de plus, par exemple `xml_item.content_html_clean`, à côté de l'original.
- Avantages : l'API reste simple, et le HTML propre est prêt pour la migration vers Markdown.
- Inconvénient : il faut régénérer et recharger la base à chaque changement de règle.

**Recommandation** : (c) avec une colonne séparée, ou (a) en attendant. Les deux reposent sur les mêmes règles, qu'on peut écrire et tester une seule fois.

## 5. Ce qui va au-delà du simple nettoyage

Ces points seront à traiter de toute façon, quelle que soit l'option :
- **Convertir les lecteurs Flash** (`<object>`, `<embed>`) en iframes modernes : un lecteur YouTube Flash contient l'identifiant de la vidéo, qu'on peut réutiliser dans `https://www.youtube.com/embed/<id>`. Les MP3 demandent une balise `<audio>`.
- **Passer les images et les iframes en `https://`**, quand le site d'origine le permet.
- **Rapatrier les images** de `www.wegofunk.com/photo/…`, qui disparaîtront avec Wmaker : réécrire leurs adresses vers le nouvel hébergement.
- **Réécrire les liens internes** `…_a<number>.html`, `…_r<number>.html` et `/notes/…_b<id>.html` vers les nouvelles pages.
- **Retirer les restes de Wmaker** (`<!--PARAGRAPH -->`, paramètres `?v=` des images).

## 6. Les étapes, le moment venu

- [ ] Choisir entre (a) et (c).
- [ ] Écrire les règles de nettoyage et leurs tests, avec de vrais extraits de la base : une vidéo YouTube en iframe, un lecteur Flash, un `<script>` publicitaire, un `onclick`.
- [ ] Mesurer ce que le nettoyage retire, article par article, pour vérifier qu'on ne perd pas de contenu utile.
- [ ] Convertir les lecteurs Flash, en commençant par YouTube (le plus fréquent).
- [ ] Brancher le résultat sur l'API et le front.
