import { readFileSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { XMLParser } from "fast-xml-parser";

const __dirname = dirname(fileURLToPath(import.meta.url));
// Les données (non versionnées) restent dans data/article-reconstruction/.
export const DATA_DIR = join(__dirname, "../../data/article-reconstruction");

export function buildPhotoUrls(p) {
  const keys = [
    "photo",
    "photo_default",
    "photo_imagette",
    "photo_imagette_16_9",
    "photo_grande",
    "photo_mobile",
    "photo_iphone",
    "photo_thumb1",
    "photo_thumb2",
    "photo_medium",
    "photo_medium_16_9",
    "photo_large",
    "photo_large_16_9",
    "photo_large_x2",
    "photo_large_x2_16_9",
  ];
  const photos = {};
  for (const k of keys) {
    if (p[k] && p[k] !== "none") photos[k] = p[k];
  }
  return Object.keys(photos).length ? photos : null;
}

export function extractEmbeddedMedia(item) {
  if (!item) return null;
  const content = item["content:encoded"]?.["__cdata"] ?? "";
  const media = [];

  const iframeRe = /<iframe[^>]+src="([^"]+)"[^>]*>/gi;
  let m;
  while ((m = iframeRe.exec(content)) !== null) {
    media.push({ type: "iframe", url: m[1] });
  }

  return media.length ? media : null;
}

export function reconstruct(dir = DATA_DIR, articleId = "59091081") {
  // TODO Get by api or get all data by api and archive the files, better solution
  const post = JSON.parse(readFileSync(join(dir, "post-get.json"), "utf8"));
  const paragraphsRaw = JSON.parse(
    readFileSync(join(dir, "paragraph-getAll.json"), "utf8")
  );
  const xmlRaw = readFileSync(
    join(dir, "backup_01-01-2011_31-12-2011.xml"),
    "utf8"
  );

  // --- Paragraphes ---
  const paragraphs = Object.entries(paragraphsRaw)
    .filter(([k]) => !isNaN(k))
    .map(([, p]) => p)
    .filter((p) => p.parent_id === articleId)
    .sort((a, b) => Number(a.position) - Number(b.position));

  // --- XML ---
  const parser = new XMLParser({
    ignoreAttributes: false,
    attributeNamePrefix: "@_",
    cdataPropName: "__cdata",
    isArray: (name) => name === "item" || name === "category",
  });
  const xml = parser.parse(xmlRaw);
  const items = xml?.rss?.channel?.item ?? [];
  const xmlItem = items.find(
    (item) => String(item["wp:post_id"]) === articleId
  );

  const xmlCategories = Array.isArray(xmlItem?.category)
    ? xmlItem.category
        .filter((c) => c["@_domain"] === "category")
        .map((c) => (typeof c === "object" ? c["#text"] ?? c.__cdata : c))
        .filter(Boolean)
    : [];

  const xmlTags = Array.isArray(xmlItem?.category)
    ? xmlItem.category
        .filter((c) => c["@_domain"] === "post_tag")
        .map((c) => (typeof c === "object" ? c["#text"] ?? c.__cdata : c))
        .filter(Boolean)
    : [];

  // --- Paragraphes reconstruits ---
  const reconstructedParagraphs = paragraphs.map((p) => {
    const item = {
      id: p.id,
      position: Number(p.position),
      subheading: p.subheading || null,
      text_html: p.text || null,
      align: p.align || null,
      caption: p.caption || null,
      bgcolor: p.bgcolor || null,
      bordure: p.bordure || null,
      photos: buildPhotoUrls(p),
    };
    for (const k of Object.keys(item)) {
      if (item[k] === null || item[k] === "") delete item[k];
    }
    return item;
  });

  // --- Article ---
  const article = {
    id: post.id,
    number: post.number,
    type: post.type || null,
    title: post.title,
    subtitle: post.subtitle || null,
    leadin: post.leadin || null,
    first_paragraph: post.first_paragraph || null,
    author: post.author,
    owner_id: post.owner,
    pub_date: post.pub_date,
    modified_date: post.modified_date,
    status: xmlItem?.["wp:status"] ?? post.status,
    is_news: post.is_news,
    allow_comments: post.allow_comments,
    comment_count: Number(post.comments),
    views: Number(post.views),
    position: Number(post.position),
    category: xmlCategories.length ? xmlCategories : null,
    tags: [...new Set([...(post.tags ?? []), ...xmlTags])],
    url: post.url,
    restriction: post.restriction,
    parent_id: post.parent_id,
    folder_id: post.folder_id,
    article_photo: post.article_photo || null,
    geo:
      post.longitude !== "0" || post.latitude !== "0"
        ? { longitude: post.longitude, latitude: post.latitude }
        : null,
    meta_title: post.meta_title || null,
    embedded_media: extractEmbeddedMedia(xmlItem),
    paragraphs: reconstructedParagraphs,
    _sources: {
      post_get: "post-get.json",
      paragraph_get: "paragraph-get.json",
      paragraph_get_all: "paragraph-getAll.json",
      xml_backup: "backup_01-01-2011_31-12-2011.xml",
    },
  };

  for (const k of Object.keys(article)) {
    if (article[k] === null) delete article[k];
  }

  return article;
}

// --- Exécution directe ---
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const ARTICLE_ID = "59091081";
  const article = reconstruct(DATA_DIR, ARTICLE_ID);
  const outputPath = join(DATA_DIR, `article-${ARTICLE_ID}.json`);
  writeFileSync(outputPath, JSON.stringify(article, null, 2), "utf8");
  console.log(`Article reconstruit : ${outputPath}`);
}
