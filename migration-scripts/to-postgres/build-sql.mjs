/**
 * build-sql.mjs
 * Construit un fichier SQL qui recrée la base Wmaker de wegofunk.com dans PostgreSQL,
 * à partir des réponses de l'API (data/from-api-wmaker/) et des sauvegardes XML
 * (data/xml-backups/). Aucun appel réseau, aucune connexion à la base.
 *
 * Usage :
 *   node migration-scripts/to-postgres/build-sql.mjs [fichier-sortie]
 *
 * Par défaut, le fichier est écrit dans data/postgres/wegofunk.sql (non versionné :
 * il contient des données personnelles). On le charge ensuite avec :
 *   createdb wegofunk
 *   psql -v ON_ERROR_STOP=1 -d wegofunk -f data/postgres/wegofunk.sql
 *
 * Le fichier recrée le schéma `wmaker` dans une transaction : on peut le recharger
 * autant de fois qu'on veut.
 */

import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { basename, dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  adminAccountRows,
  apiRows,
  commentRow,
  galleryRow,
  insertSql,
  memberRow,
  mergeWxrExports,
  paragraphRow,
  parseWxr,
  postRow,
  resolveSectionParents,
  sectionRow,
  tagLinkRow,
  uniqueBy,
} from "./lib.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "../..");
const DATA = join(ROOT, "data");
const API = join(DATA, "from-api-wmaker");

const SOURCES = {
  sections: join(API, "rubriques-sections/sections-getAll.json"),
  posts: join(API, "posts/post-getAll-full.json"),
  paragraphs: [join(API, "posts/paragraph-getAll.json")],
  authors: join(API, "posts/authors.json"),
  comments: join(API, "comments/comment-getAll-full.json"),
  tags: join(API, "tags/tag-getAll-full.json"),
  galleries: join(API, "galery.getAll.json"),
  members: join(DATA, "scripts/users/user-getAll-full.json"),
  xmlDir: join(DATA, "xml-backups"),
};

const MAIN_SITE = { id: "main", base_url: "https://www.wegofunk.com", title: "Wegofunk" };

const output = resolve(process.argv[2] ?? join(DATA, "postgres/wegofunk.sql"));

function readJson(path) {
  if (!existsSync(path)) {
    console.warn(`⚠️  absent, ignoré : ${relative(ROOT, path)}`);
    return null;
  }
  return JSON.parse(readFileSync(path, "utf-8"));
}

const rowsOf = (path) => apiRows(readJson(path) ?? []);

// ─── XML ──────────────────────────────────────────────────────────────────────

const xmlFiles = existsSync(SOURCES.xmlDir)
  ? readdirSync(SOURCES.xmlDir).filter((f) => f.endsWith(".xml"))
  : [];
const wxr = mergeWxrExports(
  xmlFiles.map((f) => parseWxr(readFileSync(join(SOURCES.xmlDir, f), "utf-8"), f)),
);

// ─── API ──────────────────────────────────────────────────────────────────────

const comments = uniqueBy(rowsOf(SOURCES.comments).map((c) => commentRow(c)), (r) => r.id);
const mainSiteId = comments.find((c) => c.wmaker_site_id)?.wmaker_site_id ?? null;

const sites = uniqueBy(
  [
    { ...MAIN_SITE, wmaker_site_id: mainSiteId },
    ...wxr.sites.map((s) => ({
      ...s,
      wmaker_site_id: s.id === "main" ? mainSiteId : null,
    })),
  ],
  (s) => s.id,
);

const sections = resolveSectionParents(
  uniqueBy(rowsOf(SOURCES.sections).map((s) => sectionRow(s)), (r) => r.id),
);
const posts = uniqueBy(rowsOf(SOURCES.posts).map((p) => postRow(p)), (r) => r.id);
const postIds = new Set(posts.map((p) => p.id));

const allParagraphs = uniqueBy(
  SOURCES.paragraphs.flatMap(rowsOf).map(paragraphRow),
  (r) => r.id,
);
const paragraphs = allParagraphs.filter((p) => postIds.has(p.post_id));

const tagLinks = uniqueBy(
  rowsOf(SOURCES.tags)
    .map(tagLinkRow)
    .filter((t) => t.object_id !== null && t.tag),
  (r) => `${r.object_type}|${r.object_id}|${r.tag}`,
);
const galleries = uniqueBy(rowsOf(SOURCES.galleries).map((g) => galleryRow(g)), (r) => r.id);
const members = uniqueBy(rowsOf(SOURCES.members).map(memberRow), (r) => r.id);
const adminAccounts = uniqueBy(
  adminAccountRows(readJson(SOURCES.authors) ?? {}).filter((a) => a.id !== null),
  (r) => r.id,
);

// ─── Écriture ─────────────────────────────────────────────────────────────────

const tables = [
  ["site", sites],
  ["section", sections],
  ["admin_account", adminAccounts],
  ["post", posts],
  ["paragraph", paragraphs],
  ["comment", comments],
  ["tag_link", tagLinks],
  ["gallery", galleries],
  ["member", members],
  ["xml_category", wxr.categories.filter((c) => c.nicename)],
  ["xml_item", wxr.items.filter((i) => i.post_id !== null)],
  ["xml_comment", wxr.comments.filter((c) => c.id !== null && c.post_id !== null)],
];

const schema = readFileSync(join(__dirname, "schema.sql"), "utf-8");
const sql = [
  `-- Généré par migration-scripts/to-postgres/build-sql.mjs le ${new Date().toISOString()}`,
  "-- Contient des données personnelles : ne pas publier.",
  "SET client_encoding = 'UTF8';",
  "SET standard_conforming_strings = on;",
  "BEGIN;",
  schema,
  "SET search_path = wmaker;",
  ...tables.map(([name, rows]) => insertSql(name, rows)),
  "COMMIT;",
  "",
].join("\n");

mkdirSync(dirname(output), { recursive: true });
writeFileSync(output, sql);

console.log(`✅ ${relative(ROOT, output)} (${(sql.length / 1e6).toFixed(1)} Mo)`);
console.log(`   ${xmlFiles.length} exports XML : ${xmlFiles.map((f) => basename(f)).join(", ")}`);
for (const [name, rows] of tables) console.log(`   ${name.padEnd(14)} ${rows.length}`);
if (allParagraphs.length !== paragraphs.length) {
  console.log(`   ⚠️  ${allParagraphs.length - paragraphs.length} paragraphes sans article connu, ignorés`);
}
