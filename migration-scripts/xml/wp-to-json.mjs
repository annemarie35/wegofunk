/**
 * wp-to-json.mjs
 * Convertit un export XML WordPress (WXR) en fichiers JSON
 *
 * Usage :
 *   node wp-to-json.mjs <fichier.xml> [dossier-sortie]
 *
 * Exemple :
 *   node wp-to-json.mjs export.xml ./output
 *
 * Dépendances :
 *   npm install fast-xml-parser
 */

import { XMLParser } from "fast-xml-parser";
import { readFileSync, writeFileSync, mkdirSync } from "fs";
import { resolve, join } from "path";

// ─── Arguments ────────────────────────────────────────────────────────────────

const [, , inputFile, outputDir = "./output"] = process.argv;

if (!inputFile) {
  console.error("❌  Usage : node wp-to-json.mjs <fichier.xml> [dossier-sortie]");
  process.exit(1);
}

// ─── Lecture et parsing XML ───────────────────────────────────────────────────

const xml = readFileSync(resolve(inputFile), "utf-8");

const parser = new XMLParser({
  ignoreAttributes: false,
  attributeNamePrefix: "@_",
  cdataPropName: "__cdata",
  parseTagValue: true,
  allowBooleanAttributes: true,
});

const parsed = parser.parse(xml);
const channel = parsed?.rss?.channel;

if (!channel) {
  console.error("❌  Fichier XML invalide ou non reconnu comme export WordPress.");
  process.exit(1);
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

const text = (val) => {
  if (!val) return "";
  if (typeof val === "object" && val.__cdata) return val.__cdata.trim();
  return String(val).trim();
};

const array = (val) => {
  if (!val) return [];
  return Array.isArray(val) ? val : [val];
};

// ─── Métadonnées du site ──────────────────────────────────────────────────────

const site = {
  title: text(channel.title),
  link: text(channel.link),
  description: text(channel.description),
  language: text(channel.language),
  exportDate: text(channel["wp:wxr_version"]) ? new Date().toISOString() : undefined,
  baseUrl: text(channel["wp:base_site_url"]),
  blogUrl: text(channel["wp:base_blog_url"]),
};

// ─── Auteurs ──────────────────────────────────────────────────────────────────

const authors = array(channel["wp:author"]).map((a) => ({
  id: text(a["wp:author_id"]),
  login: text(a["wp:author_login"]),
  email: text(a["wp:author_email"]),
  displayName: text(a["wp:author_display_name"]),
  firstName: text(a["wp:author_first_name"]),
  lastName: text(a["wp:author_last_name"]),
}));

// ─── Catégories & Tags ────────────────────────────────────────────────────────

const categories = array(channel["wp:category"]).map((c) => ({
  id: text(c["wp:term_id"]),
  slug: text(c["wp:category_nicename"]),
  parent: text(c["wp:category_parent"]) || null,
  name: text(c["wp:cat_name"]),
}));

const tags = array(channel["wp:tag"]).map((t) => ({
  id: text(t["wp:term_id"]),
  slug: text(t["wp:tag_slug"]),
  name: text(t["wp:tag_name"]),
}));

// ─── Items (posts, pages, médias…) ───────────────────────────────────────────

const allItems = array(channel.item);

const parseItem = (item) => {
  // Taxonomies attachées (catégories et tags)
  const itemCategories = array(item.category)
    .filter((c) => c["@_domain"] === "category")
    .map((c) => ({ slug: c["@_nicename"], name: text(c) }));

  const itemTags = array(item.category)
    .filter((c) => c["@_domain"] === "post_tag")
    .map((c) => ({ slug: c["@_nicename"], name: text(c) }));

  // Métadonnées personnalisées (custom fields)
  const meta = {};
  array(item["wp:postmeta"]).forEach((m) => {
    const key = text(m["wp:meta_key"]);
    const val = text(m["wp:meta_value"]);
    if (key && !key.startsWith("_")) meta[key] = val; // ignore les clés internes WP
  });

  return {
    id: text(item["wp:post_id"]),
    title: text(item.title),
    slug: text(item["wp:post_name"]),
    type: text(item["wp:post_type"]),
    status: text(item["wp:status"]),
    date: text(item["wp:post_date"]) || null,
    dateGmt: text(item["wp:post_date_gmt"]) || null,
    modified: text(item["wp:post_modified"]) || null,
    author: text(item["dc:creator"]),
    excerpt: text(item["excerpt:encoded"]),
    content: text(item["content:encoded"]),
    link: text(item.link),
    commentStatus: text(item["wp:comment_status"]),
    parent: text(item["wp:post_parent"]) || null,
    order: Number(text(item["wp:menu_order"])) || 0,
    categories: itemCategories,
    tags: itemTags,
    meta: Object.keys(meta).length ? meta : undefined,
    // Médias attachés
    attachmentUrl: text(item["wp:attachment_url"]) || undefined,
  };
};

const posts = allItems
  .filter((i) => text(i["wp:post_type"]) === "post")
  .map(parseItem);

const pages = allItems
  .filter((i) => text(i["wp:post_type"]) === "page")
  .map(parseItem);

const attachments = allItems
  .filter((i) => text(i["wp:post_type"]) === "attachment")
  .map(parseItem);

const others = allItems
  .filter((i) => !["post", "page", "attachment"].includes(text(i["wp:post_type"])))
  .map(parseItem);

// ─── Écriture des fichiers JSON ───────────────────────────────────────────────

mkdirSync(resolve(outputDir), { recursive: true });

const write = (filename, data) => {
  const path = join(resolve(outputDir), filename);
  writeFileSync(path, JSON.stringify(data, null, 2), "utf-8");
  console.log(`✅  ${filename.padEnd(22)} → ${data.length ?? "—"} entrée(s)`);
};

console.log("\n📦  Export WordPress → JSON\n");
console.log(`   Site    : ${site.title} (${site.baseUrl})`);
console.log(`   Sortie  : ${resolve(outputDir)}\n`);

write("site.json",        [site]);
write("authors.json",     authors);
write("categories.json",  categories);
write("tags.json",        tags);
write("posts.json",       posts);
write("pages.json",       pages);
write("attachments.json", attachments);

if (others.length) write("others.json", others);

// Fichier consolidé tout-en-un
const full = { site, authors, categories, tags, posts, pages, attachments, others };
writeFileSync(
  join(resolve(outputDir), "full.json"),
  JSON.stringify(full, null, 2),
  "utf-8"
);
console.log(`✅  full.json             → tout consolidé`);

console.log("\n🎉  Terminé !\n");
