import { describe, expect, it } from "vitest";
import {
  adminAccountRows,
  apiRows,
  commentRow,
  insertSql,
  mergeWxrExports,
  paragraphRow,
  parseWxr,
  postRow,
  resolveSectionParents,
  rfc2822ToIso,
  sectionRow,
  siteIdFromUrl,
  sqlLiteral,
  tagLinkRow,
  toBool,
  toTimestamp,
} from "./lib.mjs";

describe("conversions", () => {
  it("lit les booléens de Wmaker", () => {
    expect(toBool("oui")).toBe(true);
    expect(toBool("non")).toBe(false);
    expect(toBool(true)).toBe(true);
    expect(toBool("   ")).toBe(null);
    expect(toBool(null)).toBe(null);
  });

  it("garde les dates de l'API et écarte les dates vides", () => {
    expect(toTimestamp("2011-02-23 17:39:00")).toBe("2011-02-23 17:39:00");
    expect(toTimestamp("2025-10-01 15:35:52.095397")).toBe("2025-10-01 15:35:52.095397");
    expect(toTimestamp("0000-00-00 00:00:00")).toBe(null);
    expect(toTimestamp("")).toBe(null);
  });

  it("convertit les dates RFC 2822 du XML", () => {
    expect(rfc2822ToIso("Wed, 23 Feb 2011 17:39:00 +0100")).toBe("2011-02-23T17:39:00+01:00");
    expect(rfc2822ToIso("Mon, 3 Apr 2020 11:44:35 +0200")).toBe("2020-04-03T11:44:35+02:00");
    expect(rfc2822ToIso("n'importe quoi")).toBe(null);
  });
});

describe("apiRows", () => {
  it("lit un objet indexé et ignore results, stat, generated_in", () => {
    expect(apiRows({ 0: { id: "1" }, 1: { id: "2" }, results: 2, stat: "ok" })).toEqual([
      { id: "1" },
      { id: "2" },
    ]);
  });

  it("lit un tableau qui mélange lignes et statuts", () => {
    expect(apiRows([{ id: "1" }, "3901", "ok"])).toEqual([{ id: "1" }]);
  });

  it("lit les pages de comment-getAll-full", () => {
    const pages = [{ page: 1, data: { 0: { id: "8" } } }, { page: 2, data: [{ id: "9" }] }];
    expect(apiRows(pages).map((r) => r.id)).toEqual(["8", "9"]);
  });
});

describe("rubriques", () => {
  it("traite 0 et -1 comme une racine, en gardant la valeur d'origine", () => {
    const root = sectionRow({ id: "29873", parent_id: "-1", title: "BRASIL / LATIN", number: "1" });
    expect(root.parent_id).toBe(null);
    expect(root.raw_parent_id).toBe(-1);
    expect(sectionRow({ id: "2", parent_id: "0", title: "JEUX" }).parent_id).toBe(null);
    expect(sectionRow({ id: "3", parent_id: "29877", title: "CD" }).parent_id).toBe(29877);
  });

  it("détache une rubrique dont le parent est inconnu", () => {
    const rows = resolveSectionParents([
      sectionRow({ id: "1", parent_id: "0", title: "A" }),
      sectionRow({ id: "2", parent_id: "1", title: "B" }),
      sectionRow({ id: "3", parent_id: "999", title: "C" }),
    ]);
    expect(rows.map((r) => r.parent_id)).toEqual([null, 1, null]);
    expect(rows[2].raw_parent_id).toBe(999);
  });
});

describe("articles", () => {
  const api = {
    id: "59091081",
    title: "Les mille vies de Melvin",
    status: "",
    type: "",
    number: "4171",
    owner: "6425",
    parent_id: "29879",
    folder_id: "0",
    is_news: "non",
    allow_comments: null,
    views: "447",
    comments: "0",
    latitude: "0",
    trackback: null,
    googleamp: "x",
    pub_date: "2011-02-23 17:39:00",
  };

  it("donne un statut et un type explicites aux valeurs vides", () => {
    const row = postRow(api);
    expect(row.status).toBe("publie");
    expect(row.type).toBe("article");
    expect(postRow({ ...api, status: "nonpret", type: "breve" })).toMatchObject({
      status: "nonpret",
      type: "breve",
    });
  });

  it("garde les deux identifiants et les liens", () => {
    expect(postRow(api)).toMatchObject({
      id: 59091081,
      number: 4171,
      owner_id: 6425,
      section_id: 29879,
      folder_id: null,
      views: 447,
      comment_count: 0,
      is_news: false,
      allow_comments: null,
    });
  });

  it("range les champs rares dans extra", () => {
    expect(postRow(api).extra).toEqual({ googleamp: "x" });
  });
});

describe("paragraphes, commentaires, tags, comptes", () => {
  it("regroupe les formats de photo", () => {
    const row = paragraphRow({
      id: "43488166",
      parent_id: "59091081",
      position: "1",
      photo: "https://www.wegofunk.com/photo/art/grande/59091081-43488166.jpg",
      photo_mobile: "none",
      photo_old_path: "",
    });
    expect(row.post_id).toBe(59091081);
    expect(row.photos).toEqual({
      photo: "https://www.wegofunk.com/photo/art/grande/59091081-43488166.jpg",
    });
  });

  it("donne un type explicite à l'objet commenté", () => {
    expect(commentRow({ id: "1", object_id: "4432604", type: "" }).object_type).toBe("article");
    expect(commentRow({ id: "2", object_id: "81037", type: "galerie" }).object_type).toBe("galerie");
  });

  it("lit un lien de tag", () => {
    expect(
      tagLinkRow({ object_id: "193543", type: "article", tag: "Wax Poetics", parent_id: "1146" }),
    ).toEqual({ object_type: "article", object_id: 193543, tag: "Wax Poetics", parent_id: 1146 });
  });

  it("lit authors.json", () => {
    expect(adminAccountRows({ author: [{ id: "138", author: "Mys35" }], stat: "ok" })).toEqual([
      { id: 138, name: "Mys35" },
    ]);
  });
});

const wxr = (base, exported, items) => `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"
  xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:wp="http://wordpress.org/export/1.0/"
  xmlns:excerpt="http://wordpress.org/export/1.1/excerpt/">
<channel>
<title>Titre du site</title>
<link>${base}</link>
<pubDate>${exported}</pubDate>
<wp:base_blog_url>${base}</wp:base_blog_url>
<wp:category><wp:category_nicename>CD-VINYLS</wp:category_nicename><wp:category_parent>CHRONIQUES</wp:category_parent><wp:cat_name>CD :: VINYLS</wp:cat_name></wp:category>
${items}
</channel>
</rss>`;

const item = (title) => `<item>
<title><![CDATA[${title}]]></title>
<link>https://www.wegofunk.com/1999_a12.html</link>
<dc:creator>Julien</dc:creator>
<category domain="category" nicename="CD-VINYLS">CD :: VINYLS</category>
<category domain="category" nicename="NEWS">NEWS</category>
<dc:contributor>6425</dc:contributor>
<excerpt:encoded></excerpt:encoded>
<content:encoded><![CDATA[<div class="texte">C'est \\ ok</div>]]></content:encoded>
<wp:post_id>4432604</wp:post_id>
<wp:post_date>Wed, 23 Feb 2011 17:39:00 +0100</wp:post_date>
<wp:comment_status>open</wp:comment_status>
<wp:status>publish</wp:status>
<wp:menu_order>12</wp:menu_order>
<wp:comment>
<wp:comment_id>3104702</wp:comment_id>
<wp:comment_author>Toto</wp:comment_author>
<wp:comment_author_IP>109.0.36.81</wp:comment_author_IP>
<wp:comment_date>2012-06-20 14:25:00</wp:comment_date>
<wp:comment_content><![CDATA[Merci !]]></wp:comment_content>
<wp:comment_approved>1</wp:comment_approved>
<wp:comment_parent>4432604</wp:comment_parent>
</wp:comment>
</item>`;

describe("parseWxr", () => {
  it("reconnaît le site d'après son adresse", () => {
    expect(siteIdFromUrl("https://www.wegofunk.com")).toBe("main");
    expect(siteIdFromUrl("https://www.wegofunk.com/mys35")).toBe("mys35");
    expect(siteIdFromUrl("https://www.wegofunk.com/lemangedisque/")).toBe("lemangedisque");
  });

  it("lit un article, ses catégories et ses commentaires", () => {
    const parsed = parseWxr(
      wxr("https://www.wegofunk.com/mys35", "Thu, 05 Mar 2026 10:43:22 +0100", item("1999")),
      "blog.xml",
    );
    expect(parsed.site.id).toBe("mys35");
    expect(parsed.exportedAt).toBe("2026-03-05T10:43:22+01:00");
    expect(parsed.categories).toEqual([
      { site_id: "mys35", nicename: "CD-VINYLS", name: "CD :: VINYLS", parent_nicename: "CHRONIQUES" },
    ]);
    expect(parsed.items[0]).toMatchObject({
      post_id: 4432604,
      number: 12,
      title: "1999",
      creator: "Julien",
      contributor: 6425,
      status: "publish",
      excerpt_html: null,
      content_html: '<div class="texte">C\'est \\ ok</div>',
      categories: ["CD-VINYLS", "NEWS"],
      pub_date: "2011-02-23T17:39:00+01:00",
    });
    expect(parsed.comments[0]).toEqual({
      site_id: "mys35",
      id: 3104702,
      post_id: 4432604,
      author: "Toto",
      author_email: null,
      author_url: null,
      date: "2012-06-20 14:25:00",
      approved: true,
      type: null,
      user_id: null,
      content: "Merci !",
    });
  });

  it("n'importe pas l'adresse IP des commentateurs", () => {
    const parsed = parseWxr(wxr("https://www.wegofunk.com", "", item("x")), "a.xml");
    expect(JSON.stringify(parsed.comments)).not.toContain("109.0.36.81");
  });

  it("garde la version de l'export le plus récent", () => {
    const old = parseWxr(
      wxr("https://www.wegofunk.com", "Sat, 21 Sep 2024 10:00:00 +0200", item("Ancien")),
      "old.xml",
    );
    const recent = parseWxr(
      wxr("https://www.wegofunk.com", "Wed, 04 Mar 2026 10:00:00 +0100", item("Récent")),
      "recent.xml",
    );
    const merged = mergeWxrExports([recent, old]);
    expect(merged.items).toHaveLength(1);
    expect(merged.items[0]).toMatchObject({ title: "Récent", source_file: "recent.xml" });
  });
});

describe("génération SQL", () => {
  it("échappe les valeurs", () => {
    expect(sqlLiteral(null)).toBe("NULL");
    expect(sqlLiteral(true)).toBe("TRUE");
    expect(sqlLiteral(12)).toBe("12");
    expect(sqlLiteral("L'équipe \\ ok")).toBe("'L''équipe \\ ok'");
    expect(sqlLiteral("a\u0000b")).toBe("'ab'");
    expect(sqlLiteral({ a: "l'x" })).toBe(`'{"a":"l''x"}'::jsonb`);
    expect(sqlLiteral(["A", "B"])).toBe("ARRAY['A', 'B']::text[]");
    expect(sqlLiteral([])).toBe("'{}'::text[]");
  });

  it("découpe les insertions en lots", () => {
    const rows = [{ id: 1, t: "a" }, { id: 2, t: null }, { id: 3, t: "c" }];
    const sql = insertSql("x", rows, { batchSize: 2 });
    expect(sql.match(/INSERT INTO x \(id, t\) VALUES/g)).toHaveLength(2);
    expect(sql).toContain("(2, NULL)");
    expect(insertSql("x", [])).toBe("");
  });
});
