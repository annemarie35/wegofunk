# ARTICLES


Récupération de tous les articles via l'api wmaker, on a :
- il n'y a que le code html du premier[fetch_all_users.py](../../data/from-api-wmaker/fetch_all_users.py) paragraphe
- il manque l'auteur -> c'est récupérable vie `post.get`
- les notes ont un type   "type": "breve"
- les formulaires ne sont pas inclus 
- les users récupérés via l'api get all users ne sont pas l'équipe rédactionnelle
- author c'est le nom affiché
- `number` c'est le numéro dans l'admin et dans l'url https://www.wegofunk.com/Ikebe-Shakedown-Hard-Steppin-Afro-Funk-45_a2788.html


pour espérer avoir un article un peu complet, il faut 
- post.get
- post.getAll
- post.getPJ > url des pièces jointes
  - questions : si l'url est wgf ?
  - si c'est une vidéo hébergé sur wgf ?

- le post getAll renvoie t il les articles en brouillons ? oui, par exemple le 342487 a le statut   "status": "nonpret",
- sous quelle forme récupère-t-on le texte des paragraphes


## Structure d'un article
- date
- titre
- chapeau
- author : peut-être un texte libre
- owner: id de la personne connecté à l'admin qui a créé l'article
- paragraphes
  - titre
  - texte
  - pièces jointe
  - code html




## [post.getAll](https://api.wmaker.net/post-getAll_a62.html)

Retourne un tableau avec les champs :
- **id : l'id de l'article**
- summary : résumé de l'article
- title : titre de l'article
- subtitle : soutitre de l'article
- leadin : chapeau de l'article
- pub_date : date de rédaction
- status : etat de publication du l'article (publié, stock, brouillon)
- **author : auteur de l'article**
- views : compteur de visites
- parent_id : l'id de la rubrique
- is_news : est ce que l'article apparait dans le module news (oui, non)
- type : type (brêve, article)
- number : numéro interne de l'article
- **owner : l'id de propriétaire de l'article**
- folder_id : l'id de dossier
- allow_comments : est ce que l'article est commentable (oui, non)
- position : ponderation de l'article
- modified_date : date de modification
- comments : nombre de commentaires
- first_paragraph : le premier paragraphe
- longitude : longitude, géolocalisation de l'article
- latitude : latitude, géolocalisation de l'article

```json
  {
    "id": "59091081",
    "summary": "",
    "title": "Les mille vies de Melvin",
    "subtitle": "",
    "leadin": "Texte",
    "pub_date": "2011-02-23 17:39:00",
    "status": "",
    "author": "",
    "views": "447",
    "parent_id": "29879",
    "is_news": "non",
    "type": "",
    "number": "4171",
    "owner": "6425",
    "folder_id": "115746",
    "id_reel": null,
    "allow_comments": null,
    "trackback": null,
    "position": "10",
    "modified_date": "2021-09-23 18:04:00",
    "leadin_bgcolor": null,
    "leadin_border": null,
    "comments": "0",
    "article_photo": "59091081-43488166.jpg",
    "first_paragraph": "Texte",
    "longitude": "0",
    "latitude": "0",
    "meta_title": "",
    "googleamp": null,
    "url": "https://www.wegofunk.com/Les-mille-vies-de-Melvin_a4171.html"
  }
```

```xml
<item>
<title><![CDATA[Les mille vies de Melvin]]></title>
<link>https://www.wegofunk.com/Les-mille-vies-de-Melvin_a4171.html</link>
<pubDate>Wed, 23 Feb 2011 17:39:00 +0100</pubDate>
<dc:creator></dc:creator>
<category domain="category" nicename="INTERVIEWS">INTERVIEWS</category>
<dc:contributor>6425</dc:contributor>
<guid isPermaLink="false"></guid>
<excerpt:encoded><![CDATA[texte]]></excerpt:encoded>
<content:encoded><![CDATA[<!--PARAGRAPH --> <div class="photo left" style="text-align:center"> <a href="https://www.wegofunk.com/photo/art/grande/59091081-43488166.jpg" target="_blank"> <img id="img-59091081-43488166" src="https://www.wegofunk.com/photo/art/default/59091081-43488166.jpg?v=1632409750" alt="" title="" /> </a> </div> <div class="texte"> <strong>Qui est Melvin Van Peebles ?</strong> <br /> &nbsp; <br /> Je suis&nbsp; un «&nbsp;amerloque&nbsp;» mais j'ai passé pas mal de temps&nbsp; ici en France. Je suis allé dans pas mal de pays mais je suis souvent à Paris, à New York et quelques foi]]></content:encoded>
<wp:post_id>59091081</wp:post_id>
<wp:post_date>Wed, 23 Feb 2011 17:39:00 +0100</wp:post_date>
<wp:post_date_gmt>Wed, 23 Feb 2011 18:39:00 +0100</wp:post_date_gmt>
<wp:comment_status>open</wp:comment_status>
<wp:ping_status>open</wp:ping_status>
<wp:post_name>about</wp:post_name>
<wp:status>publish</wp:status>
<wp:post_parent>0</wp:post_parent>
<wp:menu_order>4171</wp:menu_order>
<wp:post_type>page</wp:post_type>
<wp:post_password></wp:post_password>

</item>
```

## [post.get](https://api.wmaker.net/post-get_a61.html)

On récupère l'author et les tags en dur...

```json
{
    "id": "59091081",
    "summary": "",
    "title": "Les mille vies de Melvin",
    "subtitle": "",
    "leadin": "texte",
    "status": "",
    "author": "Julien Legros",
    "views": "448",
    "parent_id": "29879",
    "is_news": false,
    "type": "",
    "number": "4171",
    "owner": "6425",
    "folder_id": "115746",
    "id_reel": null,
    "allow_comments": true,
    "trackback": null,
    "position": "10",
    "modified_date": "2021-09-23 18:04:00",
    "leadin_bgcolor": null,
    "leadin_border": null,
    "comments": "0",
    "article_photo": "59091081-43488166.jpg",
    "first_paragraph": "texte du premier paragraphe",
    "longitude": "0",
    "latitude": "0",
    "meta_title": "",
    "googleamp": null,
    "url": "https://www.wegofunk.com/Les-mille-vies-de-Melvin_a4171.html",
    "restriction": 0,
    "tags": [
        "Bill Cosby",
        "blaxploitation",
        "cinéma",
        "Earth Wind and Fire",
        "Hara-Kiri",
        "Melvin Van Peebles",
        "Stax"
    ],
    "is_une": false,
    "twitter_txt": "",
    "results": 1,
    "stat": "ok",
    "generated_in": "0.03"
}
```

Retourne un tableau avec les champs :
- id : l'id de l'article
- summary : résumé de l'article
- title : titre de l'article
- subtitle : soutitre de l'article
- leadin : chapeau de l'article
- pub_date : date de rédaction
- status : etat de publication du l'article (publié, stock, brouillon)
- author : nom de l'auteur ou du propriétaire
- views : compteur de visites
- parent_id : l'id de la rubrique
- is_news : est ce que l'article apparait dans le module news (oui, non)
- type : type (brêve, article)
- number : numéro interne de l'article
- owner : l'id du propriétaire de l'article
- allow_comments : commentair
- folder_id : l'id de dossier
- allow_comments : est ce que l'article est commentable (oui, non)
- position : ponderation de l'article
- modified_date : date de modification
- comments : nombre de commentaires
- first_paragraph : le premier paragraphe
- longitude : longitude, géolocalisation de l'article
- latitude : latitude, géolocalisation de l'article
- restriction : est soumis à des restrictions d'accès (true / false)
- is_news : propriété news activée  (true / false)
- tags : si le paramètre get_tags = true, retourne les tags de l'article
- comments : si le paramètre get_comments = true, retourne les tags de l'article
- is_une : retourne un tableau avec les clés "module" et "position"
- url : url rewritée de l'article
- twitter_txt : texte twitter sur pour cet article


![img_1.png](img_1.png)

