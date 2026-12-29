# ARBORESCENCE DU SITE

Relevé fait le 2026-12-29, à partir de trois sources :
- la page publique [Plan du site](https://www.wegofunk.com/sitemap/) ;
- les rubriques renvoyées par l'API (`section.getAll`, dans `data/from-api-wmaker/rubriques-sections/sections-getAll.json`) ;
- les articles renvoyés par l'API (`post.getAll`), pour compter les articles de chaque rubrique et de chaque dossier.

Le site s'organise en quatre ensembles :
1. **le menu de navigation**, ce que voit le visiteur ;
2. **les rubriques**, qui rangent chaque article à un seul endroit (`parent_id` de l'article) ;
3. **les dossiers thématiques**, un classement par genre musical, transversal aux rubriques (`folder_id` de l'article) ;
4. **les webservices**, des modules Wmaker comme la galerie, l'agenda ou le forum.

---

## 1. Le menu de navigation

Le menu affiché sur toutes les pages ne suit pas l'arborescence des rubriques : il regroupe des rubriques et des modules.

```
NEWS                         /NEWS_r46.html
MAGAZINE
├── ARTICLES                 /ARTICLES_r5.html
├── INTERVIEWS               /INTERVIEWS_r6.html
├── CHRONIQUES               /CHRONIQUES_r4.html
└── PHOTOS                   /photos/
MUSIQUE
├── SON DU JOUR              /LE-SON-DU-JOUR_r92.html
├── MIXES                    /PLAYLISTS-MIXES_r27.html
└── GOODIES                  /GOODIES-VIDEO-MP3_r61.html
LES DOSSIERS                 /tags/
AGENDA                       /agenda-soiree-concert-funk-soul/
LIVRE D'OR                   /Vous-aimez-et-soutenez-Wegofunk-Dites-le-nous-_a4120.html
DIVERS
├── RESEAU SOCIAL            /social/
├── FORUM                    /forum/
├── VIDEOS                   /videos/
└── BLOGS                    /LES-BLOGS_r84.html
THE END                      /THE-END_r103.html
A PROPOS                     /Wegofunk-Team_a3944.html
├── Présentation             /About_r91.html
├── Notre actualité          /Les-news_r33.html
├── 1967-2007 : 40 ans de Funk  /1967-2007-40-ans-de-Funk_r78.html
├── Boutique                 /SHOP_r24.html
├── Archives                 /ARCHIVES_r26.html
└── Partenariats             /Publicite-et-partenariat_a4046.html
FUNK SCENE                   /Groupes-Artistes_r39.html
```

Un second menu, plus court, donne accès à PHOTOS, CD :: VINYLS, LIVRES et DVD :: FILMS.

## 2. Les rubriques

Ce sont les 49 rubriques et sous-rubriques du plan du site (`parent_id = 0` à la racine dans l'API). Chaque rubrique a une adresse de la forme `/<Titre>_r<number>.html`.

Colonnes : le numéro public de la rubrique (`rN`), son identifiant interne (`id`), le nombre d'articles rangés **directement** dans la rubrique, puis le total avec ses sous-rubriques.

```
**THE-END***                      r103  id 377309     6
NEWS                              r46   id 45802    714   (total 1 020)
├── RIP                           r90   id 258039    55
├── GOODIES : VIDEO/MP3           r61   id 110269   164
└── SPOT ON                       r88   id 249438    87
LES BLOGS                         r84   id 202153   121
PLAYLISTS & MIXES                 r27   id 35258     96
LE SON DU JOUR                    r92   id 308456   268
JEUX                              r2    id 29875    107
WHAT THE FUNK                     r20   id 31366     27
ARCHIVES                          r26   id 32920      2
SHOP                              r24   id 31986      3
WEGOFUNK.COM                      r32   id 35857     12   (total 96)
├── Les news                      r33   id 36199     52
├── About                         r91   id 269627     6
├── L'équipe                      r34   id 36200      7
├── Equipe 2000-2008              r35   id 36201     10
└── Nos partenaires               r21   id 31368      9
1967-2007 : 40 ans de Funk        r78   id 181205     0   (total 31)
├── PRESENTATION DE L'EVENEMENT   r79   id 181206    28
├── QUI ORGANISE?                 r81   id 181208     1
└── A LA DECOUVERTE DU FUNK       r82   id 181209     2
WGF DJ'S - Soirée Funk Soul       r85   id 245473    29
FUNKY-PEOPLE                      r93   id 318786     0   (total 231)
├── LA SCENE FRANCAISE            r11   id 30983      1   (total 201)
│   ├── Groupes / Artistes        r39   id 41794    166
│   ├── Association / Webzine     r70   id 113176     3
│   ├── Djs / Prods               r40   id 41799     10
│   ├── Labels                    r41   id 41800      1
│   ├── Emissions de radio        r45   id 43472      4
│   ├── Disquaires                r55   id 86607      5
│   └── Salles/Bars               r71   id 113951    11
└── AROUND THE WORLD              r49   id 63334     23   (total 30)
    ├── Groupes / Bands / Artists r65   id 113067     3
    ├── Labels / Record Companies r66   id 113068     1
    └── Lieux / Venues            r69   id 113071     3
CHRONIQUES                        r4    id 29877      6   (total 1 403)
├── CD :: VINYLS                  r13   id 31205    934
├── LIVRES                        r14   id 31208     78
├── DVD :: FILMS                  r15   id 31209     93
├── 45T / 12''                    r31   id 35850     93
├── REEDITIONS                    r38   id 39339     85
└── COMPIL                        r59   id 99677    114
INTERVIEWS                        r6    id 29879    119
ARTICLES                          r5    id 29878      1   (total 191)
├── PORTRAITS                     r72   id 114430    61
├── FOCUS                         r73   id 114431    87
└── LIVE                          r74   id 114432    42
VOS ARTICLES                      r97   id 365317     4
```

Une rubrique existe dans l'API mais **n'apparaît pas dans le plan du site** : `Divers-Utile-Humeur` (r96, id 363538, 5 articles). Sa page répond, mais ne liste aucun article : ils ne sont sans doute pas publiés.

## 3. Les dossiers thématiques

Les 24 entrées de l'API avec `parent_id = -1` ne sont pas des rubriques mais des **dossiers** : aucun article n'y est rangé (`parent_id`), mais 1 337 articles y sont classés par leur `folder_id`. Les 2 564 autres articles n'ont pas de dossier.
Chaque dossier a sa page publique, avec la même forme d'adresse qu'une rubrique : par exemple `/CLASSIC-FUNK-SOUL_r9.html`.

| Dossier | Adresse | id | Articles |
|---|---|---|---|
| CLASSIC FUNK&SOUL | r9 | 29892 | 311 |
| FUNK & SOUL | r8 | 29890 | 207 |
| Jazz Grooves | r10 | 29894 | 117 |
| MODERN FUNK | r53 | 84322 | 116 |
| MADE IN FRANCE | r7 | 29886 | 113 |
| NU SCHOOL | r23 | 31855 | 105 |
| James Brown | r48 | 59392 | 65 |
| BRASIL / LATIN | r1 | 29873 | 64 |
| Afro / Afrobeat / Reggae | r36 | 36120 | 61 |
| Blaxploitation / BO | r75 | 115746 | 40 |
| HIP HOP | r43 | 42717 | 35 |
| A P Funk History | r22 | 31808 | 26 |
| MeltingPot | r42 | 42375 | 15 |
| P FUNK | r51 | 71818 | 13 |
| Disco | r47 | 49351 | 12 |
| Funk around the World | r52 | 81735 | 10 |
| La scène funk/soul actuelle | r63 | 113064 | 7 |
| Electrooo | r37 | 38369 | 6 |
| It's A James Brown's Thang | r50 | 70994 | 6 |
| SOUNDTRACK | r57 | 99675 | 4 |
| PSYCHE/ROCK | r56 | 99674 | 1 |
| La scène soul/nu soul française | r64 | 113065 | 1 |
| Library/Ovnis | r60 | 101380 | 1 |
| BROKEN BEAT / NU JAZZ | r54 | 84480 | 1 |

## 4. Les webservices

Ce sont des modules de Wmaker, listés dans le plan du site. Toutes ces adresses répondent (code 200), au 2026-12-29.

| Module | Adresse | Remarque |
|---|---|---|
| Galerie | `/photos/` | 47 galeries, 390 photos (voir [photos.md](photos.md)) |
| Vidéos | `/videos/` | |
| Agenda | `/agenda-soiree-concert-funk-soul/` | |
| Brèves | `/actualite-news-soul-funk/` | les articles de type `breve` (74). Chaque brève a pour adresse `/notes/<titre>_b<id>.html`, avec l'`id` interne et non le `number` |
| Tags | `/tags/` | 2 716 tags, chacun avec sa page `/tags/<Nom>/`. C'est l'entrée « LES DOSSIERS » du menu |
| Forum | `/forum/` | « Vos commentaires sur les articles publiés » |
| Réseau social | `/social/` | |
| Annuaire | `/links/` | page volumineuse : les liens de type `lien` (158) ? |
| Petites annonces | `/vente-disque-recherche-musicien-chanteur/` | |
| Foire aux questions | `/faq/` | |
| Glossaire | `/glossary/` | |
| Boutique | `/shop/` | |
| Google Map | `/gmap/` | |
| Newsletter | `/newsletter/` | formulaire, dynamique |
| Recherche | `/search/` | dynamique |
| Syndication XML | `/feeds/`, `/xml/syndication.rss` | |
| Agrégateur XML | `/reader/` | |
| Soumettre un article | `/submit/` | formulaire, dynamique |
| Inscription au site | `/subscription/` | formulaire, dynamique |
| Page | `/index.php?action=article` | |

S'y ajoutent les blogs, hébergés sous leur propre chemin, par exemple `/lemangedisque/` (voir [blogs.md](blogs.md)).

## 5. Les articles

- **3 901 articles** uniques dans l'API : 3 669 articles, 158 liens et 74 brèves.
- Adresse : `/<Titre>_a<number>.html`, où `number` est le numéro public de l'article.
- **Articles hors du plan** :
  - 107 articles ont `parent_id = 0`, sans rubrique ;
  - environ 35 articles pointent vers des rubriques absentes de l'API (ids 30986 à 30992, 31787, 31795, 32111 à 32122), sans doute supprimées.

## 6. Conséquences pour l'aspiration du site

Voir [le plan d'aspiration](../../plans/aspiration-site-statique.md).

- **Les rubriques et les dossiers sont paginés** par `?start=N`, avec un pas qui varie selon la rubrique : 18 pour CD :: VINYLS (`/CD-VINYLS_r13.html?start=18&order=`), 30 pour INTERVIEWS (`/INTERVIEWS_r6.html?start=30`). Ces pages sont à garder, puisque ce sont elles qui mènent aux articles.
- **Toutes les pages ont une version mobile** sous `/m/` (par exemple `/m/CD-VINYLS_r13.html`). Il faut l'exclure de l'aspiration, sinon on télécharge tout deux fois.
- **Tous les articles ne sont pas listés en ligne.** CD :: VINYLS a 934 articles dans l'API, mais sa pagination s'arrête à `start=594`, soit environ 612 articles visibles. Les autres ne sont sans doute pas publiés, et seuls l'API et le XML les ont.
- Les modules dynamiques (recherche, newsletter, soumission, inscription) n'ont pas d'intérêt dans une copie statique.
