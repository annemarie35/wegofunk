add# ANALYSE

Analyse du fichier fourni

## Images


- taille des images 
- les articles non publiés 


wp:post_type : autre chose que page ?


Ex de chronique sans son : https://www.wegofunk.com/Lamont-Dozier-Reflection-Of_a211.html




Sauvegarde des brèves ? https://www.wegofunk.com/actualite-news-soul-funk/



Nombre total de lectures : 9 438 549
Total : 3806


Liste du contenu (Total : 3634 articles)
Contenu en attente : Total : 1407 articles


# A RECUPERER
- liste des inscrits à la newsletter
- recréer adresse email mys35@wegofunk.com






Bonjour,

Désolée pour mon temps de réponse, je fais des tests le week-end quand je trouve le temps.

J'aimerais récupérer le plus de contenu possible, nous avons la plupart du temps publier directement via le backoffice.
Comme je vous le disais plus haut, b[votre système de sauvegarde par fichier xml via /admin/backup/ ne permet pas de récupérer le contenu multimédia (son, vidéos, images) :]b

Voilà un exemple du contenu texte qui contient un lien vers l'image hébergée, chez vous.
<content:encoded><![CDATA[<!--PARAGRAPH --> <div class="photo right" style="text-align:center"> <img id="img-545823-666621" src="https://www.wegofunk.com/photo/art/default/545823-666621.jpg?v=1289441777" alt="" title="" /> </div>

de mp3 :
<a class="pj" href="http://www.podtrac.com/pts/redirect.mp3?https://www.wegofunk.com/podcast/71b6.mp3">Dedicace weGOfunk par Ed Motta</a> <br /> </div>]]></content:encoded>

- J'ai remarqué aussi que le format "brèves" n'est pas exporté dans le backup.
- Je ne peux pas exporter facilement les inscrits à la newsletter (bon, un copié/collé va être un peu long mais ça reste faisable)
- Je ne peux pas récupérer les photos https://www.wegofunk.com/photos/ non plus en backup
- Si un article a été mis dans un dossier, cela n'apparait pas dans le fichier xml


Voilà, ce que j'ai pu observer, j'imagine qu'il y a d'autres choses que je ne peux pas récupérer

Que pouvez vous faire pour que je puisse récupérer mon contenu svp ?
ESt-ce que je peux joindre quelqu'un par téléphone ?

Merci beaucoup

## ARTICLES
- il y a une id dans le back office, https://www.wegofunk.com/Les-mille-vies-de-Melvin_a4171.html?preview=1 4171 mais ce n'est pas l'id de l'article en DB -> `59091081
  - récupérer les paragrapges de cet article via paragrap.getAll
  - récupérer chaque paragraphe

## PHOTOS
## INSCRITS NEWSLETTER
## AGENDA
## FORUM
## ANNUAIRE
## SONDAGES 
    https://www.wegofunk.com/admin/poll/
