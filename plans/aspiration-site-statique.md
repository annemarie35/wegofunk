# Plan — Aspirer le site pour obtenir une copie statique hébergeable

Objectif : récupérer wegofunk.com en entier sous forme de fichiers HTML, qu'on peut consulter en local et héberger n'importe où.
C'est un **filet de sécurité** : une copie fidèle du site, disponible tout de suite. Elle ne remplace pas la migration vers un format propre (Markdown), qui pourra se faire ensuite, sans urgence.

> Constat fait le 2026-12-29, à partir de la page d'accueil, du `robots.txt` et du plan du site. L'arborescence complète est dans [arborescence.md](../documentation/wmaker-legacy-analysis/arborescence.md).

---

## 1. Pourquoi c'est faisable

- **Le site est en HTML classique, rendu par le serveur.** Il ne dépend pas de JavaScript pour afficher le contenu : un aspirateur récupère les pages telles qu'on les voit.
- **Les liens internes sont relatifs** : `/Titre_a4171.html` (article), `/THE-END_r12.html` (rubrique), `/tags/Stax/`, `/photos/`, `/videos/`, `/sitemap/`. Les fichiers aspirés gardent les mêmes adresses : hébergée sur wegofunk.com, la copie **conserve toutes les anciennes URL**. Pas besoin de redirections, et le référencement est préservé.
- **Les images et les feuilles de style sont sur le même domaine** (`/photo/art/…`, `/var/style/…`). Les seuls éléments externes sont Spreadshirt, Facebook, Twitter, Google Fonts et Feedburner, et on peut s'en passer.

## 2. La méthode : `wget` en mode miroir

### Où sont écrits les fichiers

Tout est rangé dans un seul dossier de travail, `~/Developer/wegofunk-crawl`. Il est **hors du dépôt Git**, à cause du volume (plusieurs Go), mais reste dans `~/Developer`, le seul dossier autorisé par la configuration de Claude Code :

```
~/Developer/wegofunk-crawl/
├── site/        # les pages et les images aspirées : c'est ce dossier qu'on héberge
├── crawl.log    # le journal de l'aspiration (on y ajoute à chaque lancement)
├── urls.txt     # la liste des URL d'articles tirée de l'API
└── state.db     # option 2 seulement : l'état de la file d'attente
```

On le définit une fois dans le terminal, et toutes les commandes s'en servent. Elles marchent donc quel que soit le dossier d'où on les lance :

```bash
export CRAWL_DIR=~/Developer/wegofunk-crawl
mkdir -p "$CRAWL_DIR/site"
```

### La commande

```bash
wget --mirror --page-requisites --adjust-extension --convert-links \
     --restrict-file-names=windows \
     --domains=wegofunk.com,www.wegofunk.com \
     --reject-regex='(wegofunk\.com/([^/]+/)?m/|order=[^&]|/admin/|print=1|voir_commentaire=|preaction=|id_form=|numform=|/send/|/submit/|/subscription/|/members/|/social/|/forms/)' \
     --wait=1 --random-wait --tries=3 --timeout=30 \
     -P "$CRAWL_DIR/site" -nH \
     -a "$CRAWL_DIR/crawl.log" \
     https://www.wegofunk.com/ \
     https://www.wegofunk.com/ParisFunkOrchestra/index.php \
     https://www.wegofunk.com/lemangedisque/index.php \
     https://www.wegofunk.com/hocuspocus/index.php \
     https://www.wegofunk.com/mys35/index.php
```

Les quatre adresses de blogs sont données comme points de départ, parce qu'aucun lien n'y mène depuis le site principal (voir la partie 4).

| Option | Rôle |
|---|---|
| `--mirror` | Suit tous les liens du site, sans limite de profondeur |
| `--page-requisites` | Télécharge aussi les images, CSS et JS de chaque page |
| `--adjust-extension` | Ajoute `.html` ou `.css` quand l'URL n'a pas d'extension |
| `--convert-links` | Réécrit les liens pour que la copie fonctionne hors ligne et chez un autre hébergeur |
| `--restrict-file-names=windows` | Remplace le `?` des URL comme `style.css?v=123` par `@`, pour des noms de fichiers valides |
| `--domains` | Reste sur wegofunk.com |
| `--reject-regex` | Ignore la **version mobile** (`/m/` du site et `/<blog>/m/` des blogs), les **tris alternatifs** des listes (`order=` non vide), l'administration, les versions imprimables, les formulaires et l'abonnement (repris du `robots.txt`). Voir la partie 3, points 6 et 7 |
| `--wait=1 --random-wait` | Espace les requêtes, pour ne pas surcharger le serveur ni se faire bloquer par Wmaker |
| `-P "$CRAWL_DIR/site"` | Écrit les pages et les images dans `~/Developer/wegofunk-crawl/site/`, et non dans le dossier courant |
| `-nH` | Évite le sous-dossier `www.wegofunk.com/` : la racine du site est directement `site/`, prête à héberger |
| `-a "$CRAWL_DIR/crawl.log"` | **Ajoute** le journal à `~/Developer/wegofunk-crawl/crawl.log`. `-o` l'écraserait à chaque lancement, et on perdrait les erreurs des lancements précédents |

## 3. Les pièges à prévoir

1. **Des articles peuvent manquer.** `wget` ne trouve que les pages accessibles par un lien. Pour être sûre d'avoir les 3 900 articles, on fournit aussi la liste de leurs URL, que l'API donne déjà : c'est le champ `url` de `data/from-api-wmaker/posts/post-getAll-full.json`. On la passe avec `--input-file="$CRAWL_DIR/urls.txt"`.
2. **Les fichiers sous `/docs/` sont interdits par `robots.txt`**, sauf les CSS et les JS. C'est sans doute là que sont les pièces jointes : les sons et les PDF. `wget` respecte cette règle par défaut, donc il faut ajouter `-e robots=off`. C'est notre propre site, ça ne pose pas de problème, à condition de garder les exclusions de `--reject-regex`.
3. **Les articles non publiés n'y seront pas.** Les 1 407 articles en attente ne sont pas en ligne : pour ceux-là, seuls l'export XML et l'API peuvent servir.
4. **Les fonctions dynamiques ne marcheront plus** : les commentaires, la newsletter, la recherche et les formulaires. Les commentaires déjà publiés restent visibles, mais figés.
5. **Le volume** : environ 4 000 articles, 2 700 pages de tags, les rubriques, leurs pages suivantes et les galeries, soit plusieurs dizaines de milliers de pages. Avec une seconde d'attente entre les requêtes, il faut compter **de quelques heures à une journée**, et plusieurs Go d'images.
6. **Toutes les pages existent en double, dans une version mobile sous `/m/`** (par exemple `/m/CD-VINYLS_r13.html`). Sans exclusion, on télécharge tout deux fois et on double la durée. On l'exclut avec `wegofunk\.com/([^/]+/)?m/` dans `--reject-regex`, qui couvre aussi la version mobile des blogs (`/lemangedisque/m/`…). Le site statique n'en a pas besoin : on le rendra lisible sur mobile autrement.
7. **Les rubriques et les dossiers sont paginés** par `?start=N`. Le pas **varie selon la rubrique** : de 18 en 18 pour CD :: VINYLS (`?start=18&order=`, `?start=36&order=`… jusqu'à `?start=594&order=`), de 30 en 30 pour INTERVIEWS (`?start=30`, `60`, `90`). Il ne faut donc pas calculer les adresses de pagination, mais suivre les liens présents dans les pages. Ces pages sont **à garder**, puisque ce sont elles qui mènent aux articles. Trois précautions :
   - **ne pas les exclure** : la règle `order=[^&]` n'écarte que les tris alternatifs (`order=` suivi d'une valeur), qui donneraient les mêmes articles dans un autre ordre. La pagination normale a un `order=` vide ;
   - **leur donner un nom de fichier distinct** : avec `--restrict-file-names=windows`, `?start=18&order=` devient `@start=18&order=` dans le nom du fichier. Chaque page a ainsi son propre fichier ;
   - **réécrire les liens pour l'hébergement** : un hébergeur statique ignore le `?…` d'une adresse. Sans réécriture, `/CD-VINYLS_r13.html?start=18` afficherait la première page. `--convert-links` (option `wget` de la partie 2) ou l'étape finale de l'option 2 doit faire pointer chaque lien de pagination vers le bon fichier.

   Ordre de grandeur : environ 3 900 articles répartis dans les rubriques, plus 1 337 dans les dossiers, soit **environ 300 pages de pagination**. C'est peu de chose à côté du reste.

## 4. Les blogs

Quatre blogs sont hébergés sur wegofunk.com. Chacun est un **mini-site Wmaker complet**, sous son propre chemin :

| Blog | Adresse de départ | Rubriques | Pagination de l'accueil | Podcast |
|---|---|---|---|---|
| Paris Funk Orchestra | https://www.wegofunk.com/ParisFunkOrchestra/index.php | 7 | jusqu'à `start=3` | fichiers hébergés sur wegofunk (`/ParisFunkOrchestra/podcast/…`) |
| Le Mange Disque | https://www.wegofunk.com/lemangedisque/index.php | 5 | jusqu'à `start=108` | vide |
| Hocus Pocus | https://www.wegofunk.com/hocuspocus/index.php | 4 | jusqu'à `start=3` | vide |
| Dj Mys 35 | https://www.wegofunk.com/mys35/index.php | 8 | jusqu'à `start=80` | **MP3 hébergés hors de wegofunk**, sur free.fr |

> Relevé fait le 2026-12-29 sur la page d'accueil de chaque blog.

Ce qu'il faut savoir :
- **Mêmes formes d'adresse que le site principal**, préfixées par le chemin du blog : articles `/<blog>/<Titre>_aN.html`, rubriques `/<blog>/<Titre>_rN.html`, galeries `/<blog>/photos/<Titre>_gaN.html`, tags `/<blog>/tags/`, flux `/<blog>/xml/syndication.rss`, `atom.xml`, `podcast.xml` et `comment.rss`. Les mêmes règles s'appliquent donc : pagination à garder, version mobile à exclure.
- **Aucun lien n'y mène depuis la page d'accueil ni depuis le plan du site.** Il faut donner les quatre adresses comme points de départ à `wget` (partie 2) ou les mettre dans la file de départ (option 2 de la partie 5).
- **`/<blog>/` et `/<blog>/index.php` sont la même page.** L'aspiration peut l'enregistrer deux fois : ce n'est pas grave, mais l'hébergement devra servir `index.php` (ou un `index.html` équivalent) comme page d'accueil du blog.
- **Les MP3 du podcast de Dj Mys 35 sont ailleurs** : sur `funk.free.fr`, que Free a supprimé, et sur un autre site free.fr. `--domains=wegofunk.com` ne les téléchargera pas, et beaucoup ne répondent sans doute plus. Il faut en faire la liste à partir de `/mys35/xml/podcast.xml`, tenter de les récupérer à part, et retrouver les autres dans les archives personnelles.
- **Les sauvegardes XML existent pour deux blogs** : `data/xml-backups/blog_michel_backup_01-01-2000_05-03-2026.xml` (Le Mange Disque, le blog de Michel) et `blog_mys35_backup_01-01-2000_05-03-2026.xml` (Dj Mys 35). Il manque celles de Paris Funk Orchestra et de Hocus Pocus, à générer depuis l'administration de chaque blog (`/<blog>/admin/backup/`, voir [blogs.md](../documentation/wmaker-legacy-analysis/blogs.md)).

## 5. Pouvoir interrompre et relancer la récupération

L'aspiration peut durer de quelques heures à une journée. Il faut pouvoir l'interrompre (coupure réseau, mise en veille, Ctrl-C) et la reprendre sans tout recommencer.

### Ce que renvoie le serveur (vérifié le 2026-12-29)

| Ressource | `Last-Modified` / `ETag` | Conséquence |
|---|---|---|
| Pages HTML (articles, tags…) | **aucun** | `wget -N`, inclus dans `--mirror`, ne peut pas savoir si une page a changé : il **retélécharge toutes les pages** à chaque relance |
| Images (`/photo/art/…`) | oui, avec une date fictive en 2030 et un long cache | téléchargées une seule fois |

`wget` n'est pas installé sur la machine : il faut faire `brew install wget`.

### Option 1 — `wget` avec reprise simple

On remplace `--mirror` par `-r -l inf -nc`. Avec `-nc` (*no clobber*), `wget` ne retélécharge pas un fichier déjà présent. À la relance, il relit les pages déjà téléchargées pour suivre leurs liens, et reprend là où il s'était arrêté.

```bash
wget -r -l inf -nc --page-requisites --adjust-extension \
     --domains=wegofunk.com,www.wegofunk.com \
     --reject-regex='(…mêmes exclusions qu'en partie 2…)' \
     --wait=1 --random-wait --tries=3 --timeout=30 \
     -e robots=off \
     -P "$CRAWL_DIR/site" -nH \
     -a "$CRAWL_DIR/crawl.log" \
     https://www.wegofunk.com/ \
     https://www.wegofunk.com/ParisFunkOrchestra/index.php \
     https://www.wegofunk.com/lemangedisque/index.php \
     https://www.wegofunk.com/hocuspocus/index.php \
     https://www.wegofunk.com/mys35/index.php
```

Limites :
- `-nc` ne fonctionne pas avec `--convert-links` : `wget` ignore alors `-nc`. Il faut aspirer **sans** convertir les liens, puis les réécrire avec un petit script, surtout pour le `?v=123` des CSS et des images.
- Une page à moitié téléchargée lors d'une coupure est considérée comme terminée.
- On n'a pas de vue claire de ce qui reste à faire ou de ce qui a échoué, à part en fouillant `$CRAWL_DIR/crawl.log`.

### Option 2 — notre propre script avec une file d'attente persistante (recommandée)

Un script Node dans `migration-scripts/crawl/`, sur le modèle des scripts existants. Il tient un **fichier d'état**, une petite base SQLite (`$CRAWL_DIR/state.db`), avec une ligne par URL. Les pages vont dans `$CRAWL_DIR/site/`, et son journal dans `$CRAWL_DIR/crawl.log` :

| url | statut | code HTTP | tentatives | date | fichier local |
|---|---|---|---|---|---|
| `/Les-mille-vies-de-Melvin_a4171.html` | fait | 200 | 1 | … | `$CRAWL_DIR/site/Les-mille-vies-de-Melvin_a4171.html` |
| `/tags/Stax/` | à faire | | 0 | | |
| `/photo/art/…jpg` | erreur | 503 | 2 | … | |

Fonctionnement :
1. **On remplit la file au départ** avec la page d'accueil, les quatre blogs et les 3 900 URL d'articles fournies par l'API. Rien n'est oublié, même une page vers laquelle aucun lien ne mène.
2. **Le script prend une URL « à faire »**, la télécharge dans un fichier temporaire puis le renomme une fois le téléchargement terminé : aucun fichier n'est jamais à moitié écrit. Il marque ensuite l'URL « faite » et ajoute à la file les nouveaux liens trouvés dans la page.
3. **En cas de coupure**, on relance la même commande : le script repart des URL « à faire ».
4. **Pour rejouer seulement les échecs**, une option comme `--retry-errors` reprend les URL en erreur. Au maximum 3 tentatives, avec une attente plus longue entre chaque.
5. **On peut suivre l'avancement à tout moment** : « 12 430 faites, 8 210 à faire, 37 en erreur ».
6. **À la fin, une étape séparée** réécrit les liens et les noms de fichiers (`?v=` des CSS et images, `?start=N` de la pagination) pour l'hébergement. On peut la relancer autant qu'on veut, sans rien retélécharger.

Règles du script pour les adresses : il ignore tout ce qui est sous `/m/` et `/<blog>/m/`, garde `?start=N` comme une page à part entière, et ramène `?start=N&order=` à une seule forme pour ne pas enregistrer deux fois la même page.

Avantages :
- on peut relancer le script sans risque (il est idempotent) et le tester avec vitest, comme `reconstruct.js` ;
- on obtient la liste exacte des pages manquantes, qu'on peut comparer à l'API ;
- on garde la maîtrise de la vitesse : une requête par seconde, et une pause si le serveur répond 429 ou 503.

Coût : un script d'environ 200 lignes, avec ses tests.

### Dans les deux cas, pour la longue durée

- **`caffeinate -i`** devant la commande, pour empêcher le Mac de se mettre en veille.
- **Un lancement en arrière-plan** (`tmux`, ou `nohup … &`), pour pouvoir fermer le terminal.
- **Un dossier de sortie hors du dépôt Git** : `$CRAWL_DIR` (voir la partie 2).

## 6. Les étapes

- [ ] **Choisir l'option de reprise** (1 ou 2, voir la partie 5). Pour l'option 1, installer `wget`.
- [ ] **Essai limité sur INTERVIEWS** (https://www.wegofunk.com/INTERVIEWS_r6.html, r6) : 119 articles répartis sur 4 pages (`start=0`, `30`, `60`, `90`). C'est assez petit pour être rapide, et assez grand pour tester la pagination. Avec `--level=2` depuis cette page, on obtient les 4 pages de la liste, les articles qu'elles listent, leurs images, et quelques pages voisines, liées depuis le menu et les colonnes. On vérifie :
  - que les pages s'affichent bien en local, avec leurs images et leur mise en page ;
  - que les 4 pages `?start=N` sont téléchargées et reliées entre elles ;
  - que les 119 interviews sont présentes (à comparer avec les articles de `parent_id = 29879` dans l'API) ;
  - qu'aucune page `/m/` n'est téléchargée, et qu'aucune adresse utile n'est exclue (voir `$CRAWL_DIR/crawl.log`).
- [ ] **Dossier de travail** : définir `CRAWL_DIR` et créer `$CRAWL_DIR/site` (voir la partie 2).
- [ ] **Liste des URL** : extraire le champ `url` de `post-getAll-full.json` dans `$CRAWL_DIR/urls.txt`.
- [ ] **Blogs** : essai sur Hocus Pocus, le plus petit, puis vérifier que les quatre blogs sont bien aspirés. Faire la liste des MP3 externes du podcast de Dj Mys 35 et tenter de les récupérer. Générer les sauvegardes XML manquantes (Paris Funk Orchestra, Hocus Pocus).
- [ ] **Aspiration complète** : lancée en arrière-plan avec `caffeinate -i`, depuis la page d'accueil, les quatre blogs et la liste des URL, avec `-e robots=off`. En cas de coupure, la relancer (voir la partie 5).
- [ ] **Contrôles** : comparer les articles obtenus aux 3 900 identifiants de l'API, vérifier que chaque rubrique et chaque dossier a toutes ses pages de pagination (dernière page `?start=N` atteinte), vérifier qu'aucun fichier n'est sous `/m/`, et relever les erreurs 404 dans `$CRAWL_DIR/crawl.log`.
- [ ] **Hébergement** : publier `$CRAWL_DIR/site/` tel quel sur Netlify, Cloudflare Pages ou GitHub Pages. Les images seront stockées à part plutôt que dans Git, à cause de leur poids.

## 7. Ce que la copie ne règle pas

- Les articles non publiés, les brouillons et les métadonnées internes (`owner`, statut…) : il faut le XML et l'API.
- La facilité d'édition : on obtient du HTML figé, généré par Wmaker. Pour modifier ou republier proprement, il faudra la migration vers Markdown et un générateur de site statique.
