-- Schéma PostgreSQL reconstitué de la base Wmaker de wegofunk.com.
-- Voir documentation/wmaker-legacy-analysis/schema-base.md.
--
-- Tout est dans le schéma `wmaker`, recréé à chaque chargement :
-- le chargement est donc rejouable sans doublons.
--
-- Deux familles de tables :
--   - les tables de l'API (site, section, post, paragraph, comment, tag_link,
--     gallery, admin_account, member), avec les noms de colonnes de l'API ;
--   - les tables des sauvegardes XML (xml_category, xml_item, xml_comment),
--     qui couvrent aussi les blogs, absents de l'API.
-- Les vues à la fin rapprochent les deux.

DROP SCHEMA IF EXISTS wmaker CASCADE;
CREATE SCHEMA wmaker;
SET search_path = wmaker;

-- Le site principal et chaque blog sont des sites Wmaker distincts.
CREATE TABLE site (
    id              text PRIMARY KEY,          -- 'main', 'lemangedisque', 'mys35'…
    base_url        text NOT NULL UNIQUE,
    title           text,
    wmaker_site_id  bigint                     -- comment.site_id (6192 pour le site principal)
);

-- Rubriques et dossiers : une seule table chez Wmaker.
CREATE TABLE section (
    id                   bigint PRIMARY KEY,
    site_id              text NOT NULL REFERENCES site,
    number               integer,               -- URL publique …_r<number>.html
    parent_id            bigint REFERENCES section DEFERRABLE INITIALLY DEFERRED,  -- NULL pour une racine
    raw_parent_id        bigint NOT NULL,       -- valeur d'origine : 0 et -1 = racine
    title                text NOT NULL,
    description          text,
    position             integer,
    status               text,
    allow_comments       boolean,
    type                 smallint,              -- 1, 2, 3, 5, 8 : sens à confirmer
    type_display         text,                  -- 'liste' ou 'mosaique'
    type_order           smallint,
    article_count        integer,
    restriction_preview  boolean,
    restriction_delais   integer,
    meta_title           text,
    meta_keywords        text,
    modified_date        timestamp,
    url                  text
);

-- Comptes de la rédaction (cible de post.owner). Liste partielle : authors.json.
CREATE TABLE admin_account (
    id    bigint PRIMARY KEY,
    name  text
);

-- Articles, brèves et liens.
CREATE TABLE post (
    id               bigint PRIMARY KEY,        -- id du back-office et wp:post_id
    site_id          text NOT NULL REFERENCES site,
    number           integer,                   -- URL …_a<number>.html des articles et des liens (pas unique :
                                                -- les brèves ont leur numérotation, et leur URL est /notes/…_b<id>.html)
    type             text,                      -- 'article', 'lien', 'breve'
    status           text,                      -- 'publie', 'nonpret', 'stock', 'soumis', 'invis', 'del'
    title            text,
    subtitle         text,
    summary          text,
    leadin           text,
    meta_title       text,
    author           text,                      -- nom affiché, texte libre
    owner_id         bigint,                    -- → admin_account, sans clé étrangère (liste partielle)
    section_id       bigint,                    -- → section, sans clé étrangère (rubriques manquantes)
    folder_id        bigint,                    -- → section (dossier), NULL si aucun
    pub_date         timestamp,                 -- heure de Paris
    modified_date    timestamp,
    position         integer,
    is_news          boolean,
    allow_comments   boolean,
    views            integer,
    comment_count    integer,
    article_photo    text,                      -- <post_id>-<paragraph_id>.jpg
    first_paragraph  text,
    latitude         double precision,
    longitude        double precision,
    url              text,
    extra            jsonb                      -- champs rares : id_reel, trackback, googleamp…
);
CREATE INDEX post_number_idx ON post (site_id, number);
CREATE INDEX post_section_idx ON post (section_id);
CREATE INDEX post_folder_idx ON post (folder_id);

-- Le corps d'un article : des paragraphes ordonnés.
CREATE TABLE paragraph (
    id                  bigint PRIMARY KEY,
    post_id             bigint NOT NULL REFERENCES post ON DELETE CASCADE,
    position            integer,
    subheading          text,
    text                text,                   -- HTML
    html                text,                   -- code inséré (vidéo…)
    align               text,
    caption             text,
    lien_externe        text,
    lien_externe_type   text,
    thumbnail           text,
    bgcolor             text,
    bordure             text,
    breakafter          text,
    photos              jsonb                   -- les formats de la photo (photo_grande…)
);
CREATE INDEX paragraph_post_idx ON paragraph (post_id, position);

-- Commentaires de l'API. object_id est polymorphe : voir object_type.
CREATE TABLE comment (
    id              bigint PRIMARY KEY,
    site_id         text NOT NULL REFERENCES site,
    object_id       bigint NOT NULL,
    object_type     text NOT NULL,             -- 'article', 'galerie', 'produit'
    date            timestamp,
    status          text,
    username        text,
    email           text,                      -- donnée personnelle
    url             text,
    comment         text,
    highlight       boolean,
    notify          boolean,
    source          text,                      -- 'pc' ou 'phone'
    user_id         bigint,
    pers_id         bigint,
    prof_id         bigint,
    wmaker_site_id  bigint
);
CREATE INDEX comment_object_idx ON comment (object_type, object_id);

-- Tags : pas de table de tags chez Wmaker, seulement des liens texte → objet.
CREATE TABLE tag_link (
    object_type  text NOT NULL,                -- 'article', 'annuaire', 'pub', 'galerie'
    object_id    bigint NOT NULL,
    tag          text NOT NULL,
    parent_id    bigint,                       -- 0 le plus souvent ; rôle à confirmer
    PRIMARY KEY (object_type, object_id, tag)
);
CREATE INDEX tag_link_tag_idx ON tag_link (tag);

CREATE TABLE gallery (
    id              bigint PRIMARY KEY,
    site_id         text NOT NULL REFERENCES site,
    title           text,
    description     text,
    status          text,
    position        integer,
    allow_comments  boolean
);

-- Membres inscrits : données personnelles, à ne jamais publier.
CREATE TABLE member (
    id             bigint PRIMARY KEY,
    group_id       bigint,                     -- parent_id de l'API
    login          text,
    nickname       text,
    email          text,
    status         text,
    is_newsletter  boolean,
    reg_date       timestamp,
    last_login     timestamp,
    data           jsonb NOT NULL              -- tous les champs de l'API
);

-- Sauvegardes XML (format WordPress WXR).
CREATE TABLE xml_category (
    site_id           text NOT NULL REFERENCES site,
    nicename          text NOT NULL,
    name              text,
    parent_nicename   text,
    PRIMARY KEY (site_id, nicename)
);

CREATE TABLE xml_item (
    site_id         text NOT NULL REFERENCES site,
    post_id         bigint NOT NULL,           -- = post.id pour le site principal
    number          integer,                   -- wp:menu_order
    title           text,
    link            text,
    pub_date        timestamptz,
    creator         text,                      -- dc:creator
    contributor     bigint,                    -- dc:contributor = post.owner
    status          text,                      -- 'publish' ou 'private'
    comment_status  text,
    excerpt_html    text,
    content_html    text,                      -- le corps complet de l'article
    categories      text[],                    -- nicenames
    source_file     text NOT NULL,             -- l'export le plus récent l'emporte
    PRIMARY KEY (site_id, post_id)
);

-- L'adresse IP des commentateurs n'est pas importée.
CREATE TABLE xml_comment (
    site_id       text NOT NULL REFERENCES site,
    id            bigint NOT NULL,
    post_id       bigint NOT NULL,             -- wp:comment_parent
    author        text,
    author_email  text,                        -- donnée personnelle
    author_url    text,
    date          timestamp,
    approved      boolean,
    type          text,
    user_id       bigint,
    content       text,
    PRIMARY KEY (site_id, id)
);

-- Vues.

-- Un article complet : les métadonnées de l'API et le corps du XML.
CREATE VIEW article AS
SELECT p.id, p.site_id, p.number, p.url, p.type, p.status, p.title, p.subtitle, p.leadin,
       COALESCE(NULLIF(p.author, ''), x.creator) AS author,
       p.pub_date, p.modified_date,
       s.title AS section_title, f.title AS folder_title,
       p.article_photo,
       x.content_html AS body_html,
       (SELECT array_agg(t.tag ORDER BY t.tag) FROM tag_link t
         WHERE t.object_type = 'article' AND t.object_id = p.id) AS tags,
       (SELECT count(*) FROM paragraph pa WHERE pa.post_id = p.id) AS paragraph_count
FROM post p
LEFT JOIN section s ON s.id = p.section_id
LEFT JOIN section f ON f.id = p.folder_id
LEFT JOIN xml_item x ON x.site_id = p.site_id AND x.post_id = p.id;

-- Les articles dont la rubrique est inconnue (questions ouvertes du schéma).
CREATE VIEW post_without_section AS
SELECT p.id, p.number, p.title, p.status, p.section_id
FROM post p
WHERE p.section_id IS NULL
   OR NOT EXISTS (SELECT 1 FROM section s WHERE s.id = p.section_id);

-- Les numéros d'article partagés par plusieurs articles.
CREATE VIEW duplicate_post_number AS
SELECT site_id, number, array_agg(id ORDER BY id) AS post_ids, array_agg(type ORDER BY id) AS types
FROM post
GROUP BY site_id, number
HAVING count(*) > 1;
