# Schéma reconstitué de la base Wmaker

Wmaker ne donne pas accès à sa base. Ce schéma est **déduit** de ce qu'on a récupéré : les réponses de l'API (`data/from-api-wmaker/`), les sauvegardes XML (format WordPress WXR) et les exports CSV de l'administration.
C'est une hypothèse de travail, pas la vraie base : les noms de tables sont inventés, les noms de colonnes sont ceux de l'API.

> Analyse faite le 2026-12-29 sur les fichiers locaux. Les chiffres viennent de ces fichiers.

Chaque relation porte un niveau de confiance :
- **vérifié** : contrôlé sur les données (tous les identifiants se retrouvent) ;
- **probable** : cohérent avec les données, mais pas vérifié sur tout ;
- **à confirmer** : hypothèse.

---

## 1. Vue d'ensemble

```mermaid
erDiagram
    SECTION ||--o{ SECTION : "parent_id (sous-rubrique)"
    SECTION ||--o{ POST : "parent_id (rubrique)"
    SECTION ||--o{ POST : "folder_id (dossier)"
    ADMIN_ACCOUNT ||--o{ POST : "owner"
    POST ||--o{ PARAGRAPH : "parent_id"
    POST ||--o{ ATTACHMENT : "post.getPJ"
    POST ||--o{ COMMENT : "object_id, type = ''"
    GALLERY ||--o{ COMMENT : "object_id, type = 'galerie'"
    GALLERY ||--o{ GALLERY_PHOTO : ""
    POST ||--o{ TAG_LINK : "object_id, type = 'article'"
    SITE ||--o{ POST : "site_id"
    SITE ||--o{ COMMENT : "site_id"
    MEMBER }o--o{ NEWSLETTER : "is_newsletter"
```

Le site principal et chacun des quatre blogs sont des **sites** distincts dans Wmaker, chacun avec ses propres rubriques, articles, commentaires et tags. Tous les commentaires du site principal ont `site_id = 6192` : c'est sans doute l'identifiant du site wegofunk.com chez Wmaker (**probable**).

## 2. Les tables

### `post` : articles, brèves et liens (3 901 lignes dans `post.getAll`)

| Colonne | Type | Rôle |
|---|---|---|
| `id` | entier, clé | identifiant interne, celui de l'URL du back-office `/admin/page/<id>/` et du `wp:post_id` du XML |
| `number` | entier | numéro visible dans l'URL publique `…_a<number>.html` des articles et des liens. **Les brèves ont leur propre numérotation** (16 numéros, de 336 à 351, sont à la fois une brève et un article), mais ce n'est pas un problème : l'URL d'une brève utilise son `id` (voir la partie 3) |
| `type` | texte | `''` article (3 669), `lien` (158), `breve` (74) |
| `status` | texte | `''` publié (2 472), `nonpret` (909), `stock` (314), `soumis` (185), `invis` (12), `del` (9) |
| `title`, `subtitle`, `summary`, `leadin` | texte | titre, sous-titre, résumé, chapeau |
| `meta_title` | texte | titre pour le référencement |
| `author` | texte libre | nom affiché ; complet seulement avec `post.get` |
| `owner` | entier → `admin_account` | compte d'administration qui a créé l'article (32 valeurs) |
| `parent_id` | entier → `section` | rubrique (64 valeurs). Toujours `0` pour une brève, qui n'a pas de rubrique |
| `folder_id` | entier → `section`, 0 si aucun | dossier (24 dossiers utilisés, 1 337 articles) |
| `pub_date`, `modified_date` | date | |
| `position` | entier | pondération dans les listes |
| `is_news`, `is_une` | booléen | mise en avant dans le module news ou à la une |
| `allow_comments` | booléen ou vide | |
| `restriction` | entier | accès restreint |
| `views`, `comments` | entier | compteurs, **dénormalisés** |
| `article_photo` | texte | `<post_id>-<paragraph_id>.jpg` : la photo d'un paragraphe sert de vignette |
| `first_paragraph` | HTML | copie du premier paragraphe, **dénormalisée** |
| `latitude`, `longitude` | réel | géolocalisation, 0 en pratique |
| `twitter_txt`, `googleamp`, `trackback`, `id_reel`, `leadin_bgcolor`, `leadin_border` | | options d'affichage et restes, peu ou pas utilisés |
| `url` | texte | **calculée** : `/<titre-slugifié>_a<number>.html` |

Statuts : `nonpret`, `stock` et `soumis` correspondent aux 1 407 articles non publiés du plan d'aspiration. Le XML les traduit en `wp:status = private`.

### `section` : rubriques et dossiers (74 lignes)

Les rubriques et les dossiers sont **la même table** : les `folder_id` des articles pointent vers des lignes de `sections.getAll` (**vérifié** : 1 337 articles sur 1 337).

| Colonne | Rôle |
|---|---|
| `id` | identifiant interne |
| `number` | numéro de l'URL publique `…_r<number>.html` |
| `parent_id` | rubrique parente. `0` : une **rubrique racine** (CHRONIQUES, NEWS, INTERVIEWS…). `-1` : un **dossier** (Disco, James Brown, P FUNK…), auquel les articles sont rattachés par `post.folder_id` et jamais par `post.parent_id` (**vérifié** : aucun article publié n'a un dossier comme rubrique) |
| `title`, `description`, `meta_title`, `meta_keywords` | |
| `type` | `1` (52), `3` (10), `8` (10), `2` (1, ARCHIVES), `5` (1, DVD :: FILMS). Signification **à confirmer** |
| `type_display` | `liste` (65) ou `mosaique` (9) : gabarit de la page de rubrique |
| `type_order` | ordre de tri des articles |
| `position`, `status`, `allow_comments` | |
| `restriction_preview`, `restriction_delais` | accès restreint |
| `article_count` | `-1` partout : nombre d'articles par page, ou valeur par défaut (**à confirmer**). Le pas de pagination varie selon la rubrique (18, 30…) |
| `modified_date`, `url` | |

### `paragraph` : le corps des articles

Un article est une suite de paragraphes ordonnés par `position` (**vérifié** sur « Les mille vies de Melvin » : 7 paragraphes, `parent_id` = id de l'article).

| Colonne | Rôle |
|---|---|
| `id` | identifiant ; sert aussi de nom à la photo du paragraphe |
| `parent_id` → `post` | |
| `position` | ordre dans l'article |
| `subheading` | intertitre |
| `text` | texte en HTML |
| `html` | code HTML brut inséré, par exemple une vidéo YouTube |
| `align` | position de la photo : `left`, `right`… |
| `caption` | légende de la photo |
| `lien_externe`, `lien_externe_type` | lien posé sur la photo |
| `thumbnail`, `bgcolor`, `bordure`, `breakafter` | mise en forme |
| `photo`, `photo_*` | **calculées** : la même image en 14 formats (`default`, `grande`, `imagette`, `mobile`, `large_16_9`…) |

Les photos suivent la règle `/photo/art/<format>/<post_id>-<paragraph_id>.jpg?v=<horodatage>`. Le serveur ne stocke sans doute qu'une seule image par paragraphe, et génère les autres formats (**probable**).

### `attachment` : pièces jointes

Elles s'obtiennent avec `post.getPJ` (sons, PDF, sous `/docs/`). Pas encore récupérées en masse : colonnes **à confirmer**.

### `comment` (1 418 lignes, sur des articles du site principal)

| Colonne | Rôle |
|---|---|
| `id` | |
| `object_id` | id de l'objet commenté : un article (1 417) ou une galerie (1) |
| `type` | `''` article, `galerie` photo, `produit` boutique. **Relation polymorphe** : `object_id` ne pointe pas toujours vers la même table |
| `date`, `status`, `highlight`, `notify`, `source` (`pc` ou `phone`) | |
| `username`, `email`, `url` | auteur du commentaire : **données personnelles** |
| `user_id`, `pers_id`, `prof_id` | liens vers un membre, 0 pour un visiteur anonyme |
| `site_id` → `site` | |

Le XML ajoute l'adresse IP (`wp:comment_author_IP`) et `comment_approved`. Tous les `object_id` des commentaires se retrouvent dans `post.getAll` (**vérifié**).

### `tag_link` : tags (2 635 liens, 972 tags distincts)

Wmaker ne semble pas avoir de table de tags à part : chaque ligne associe un **texte** à un objet.

| Colonne | Rôle |
|---|---|
| `object_id` | id de l'objet tagué |
| `type` | `article` (2 620), `annuaire` (10), `pub` (4), `galerie` (1) : encore une relation polymorphe |
| `tag` | le texte du tag, qui donne l'URL `/tags/<tag>/` |
| `parent_id` | `0` dans 86 % des cas, sinon un id de groupe (par exemple `1146` pour « Wax Poetics »). Rôle **à confirmer** |

Les 2 620 liens de type `article` pointent tous vers un article connu (**vérifié**).

### `gallery` et `gallery_photo` : galeries (47 galeries, 390 photos)

`galery.getAll` (avec cette orthographe) donne `id`, `title`, `description`, `status`, `position`, `allow_comments`. Les photos de chaque galerie restent à récupérer : colonnes **à confirmer**.

### `admin_account` : l'équipe de rédaction

C'est la cible de `post.owner`, avec 32 comptes. **Aucune des valeurs de `owner` ne se trouve dans `user.getAll`** (**vérifié**) : l'API n'expose pas cette table. Le XML ne donne que l'identifiant (`dc:contributor`), et le nom affiché est dans `post.author`.

### `member` : les membres inscrits (804 lignes)

`user.getAll` : comptes visiteurs, abonnés et clients de la boutique. Tous ont `parent_id = 0` (groupe par défaut). La liste des champs est dans [users.md](users.md). **Ce sont des données personnelles, à ne jamais publier.**

### Les autres données, connues seulement par les exports CSV

- **Abonnés à la newsletter** : `thread_…_newsletter_abonnes.csv`, données personnelles ;
- **Réponses au formulaire 2839** : `formulaire_2839.csv`, données personnelles ;
- **Articles par dossier** : `thread_…_articles_par_dossiers.csv` (`dossier`, `titre`, `numero`), qui recoupe `post.folder_id`.

## 3. Les règles d'adresse

| Objet | URL publique | Identifiant utilisé |
|---|---|---|
| article ou lien | `/<titre>_a<number>.html` | `post.number` (**vérifié** sur les 3 669 articles et les 158 liens) |
| brève | `/notes/<titre>_b<id>.html`, listées sur `/actualite-news-soul-funk/` | `post.id`, et non `number` (**vérifié** sur les 74 brèves) |
| rubrique ou dossier | `/<titre>_r<number>.html?start=N` | `section.number` |
| galerie | `/photos/<titre>_ga<n>.html` | **à confirmer** |
| tag | `/tags/<tag>/` | `tag_link.tag` |
| photo | `/photo/art/<format>/<post_id>-<paragraph_id>.jpg` | `post.id` et `paragraph.id` |
| back-office | `/admin/page/<post.id>/` | `post.id` |
| blog | `/<blog>/…`, avec les mêmes formes | un site Wmaker à part |

Le titre dans l'URL n'est pas une clé : seul le numéro compte. Pour garder les anciennes URL, il suffit de garder `number`.

## 4. Questions ouvertes

- Le sens des valeurs de `section.type` (1, 2, 3, 5, 8).
- 107 articles ont `parent_id = 0` (sans rubrique) : 74 sont des brèves, ce qui est normal, mais il reste 28 articles et 5 liens à expliquer. Et 35 pointent vers des rubriques absentes de `sections.getAll` (`31787`, `30986`…) : rubriques supprimées, ou rubriques des blogs ?
- Le rôle de `tag_link.parent_id`.
- Les tables des pièces jointes, des photos de galerie, de l'annuaire et de la boutique.
- Les formulaires et les brèves (`type = 'note'` d'après [notes.ms](notes.ms), mais `breve` dans `post.getAll`), .

## 5. La base PostgreSQL reconstituée

Ce schéma est implémenté dans `migration-scripts/to-postgres/schema.sql`, et chargé avec les données de l'API et des exports XML. Voir l'étape 6 de [fonctionnement-et-scripts.md](../fonctionnement-et-scripts.md).
Chargement du 2026-12-29, avec les exports XML de 2001 à 2026 : **3 723 articles sur 3 901 ont leur corps complet**, venu du XML. 178 articles restent sans corps : les 74 brèves, que Wmaker n'inclut pas dans ses exports XML, 28 liens, qui n'ont sans doute qu'une adresse, et 76 articles. Parmi ces 178, 68 figurent dans les exports, mais sans contenu.

## 6. Lien avec la base de migration existante

`migration-scripts/from-xml-to-db/` contient déjà une base **cible** (SQLite et PostgreSQL) construite à partir du XML seul : `articles`, `authors`, `categories`, `tags`, `article_tags`, `article_categories`, `media`.
Le schéma de ce document est celui de la **source** Wmaker. Il montre ce qu'il faut ajouter à la base cible pour ne rien perdre : `number` (indispensable pour les URL), les paragraphes séparés, les dossiers (`folder_id`), les statuts précis, les galeries et les commentaires.
