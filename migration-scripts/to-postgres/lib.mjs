// Fonctions pures pour transformer les données Wmaker (API JSON et XML WXR)
// en lignes PostgreSQL, puis en instructions SQL.
// Aucune connexion à la base ici : build-sql.mjs écrit un fichier .sql
// qu'on charge ensuite avec psql.

import { XMLParser } from "fast-xml-parser";

// ─── Conversions de valeurs ───────────────────────────────────────────────────

export function toText(v) {
  if (v === null || v === undefined) return null;
  if (typeof v === "object") v = v.__cdata ?? v["#text"] ?? "";
  const s = String(v).replace(/\u0000/g, "");
  return s.trim() === "" ? null : s;
}

export function toInt(v) {
  const s = toText(v);
  if (s === null) return null;
  const n = Number(s.trim());
  return Number.isInteger(n) ? n : null;
}

export function toFloat(v) {
  const s = toText(v);
  if (s === null) return null;
  const n = Number(s.trim());
  return Number.isFinite(n) ? n : null;
}

const TRUE_VALUES = new Set(["oui", "true", "1", "open", "yes"]);
const FALSE_VALUES = new Set(["non", "false", "0", "closed", "no"]);

export function toBool(v) {
  if (typeof v === "boolean") return v;
  const s = toText(v)?.trim().toLowerCase();
  if (s === undefined || s === null) return null;
  if (TRUE_VALUES.has(s)) return true;
  if (FALSE_VALUES.has(s)) return false;
  return null;
}

// Dates de l'API : "2011-02-23 17:39:00" ou "2025-10-01 15:35:52.095397", heure de Paris.
export function toTimestamp(v) {
  const s = toText(v)?.trim();
  if (!s || s.startsWith("0000")) return null;
  return /^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/.test(s) ? s : null;
}

// Dates du XML : "Wed, 23 Feb 2011 17:39:00 +0100" → ISO avec décalage.
export function rfc2822ToIso(v) {
  const s = toText(v)?.trim();
  if (!s) return null;
  const m = s.match(
    /^\w{3}, (\d{1,2}) (\w{3}) (\d{4}) (\d{2}):(\d{2}):(\d{2}) ([+-]\d{2})(\d{2})$/,
  );
  if (!m) return null;
  const months = "JanFebMarAprMayJunJulAugSepOctNovDec";
  const month = months.indexOf(m[2]) / 3 + 1;
  if (month < 1) return null;
  const pad = (x) => String(x).padStart(2, "0");
  return `${m[3]}-${pad(month)}-${pad(m[1])}T${m[4]}:${m[5]}:${m[6]}${m[7]}:${m[8]}`;
}

// ─── Lecture des réponses de l'API ────────────────────────────────────────────

// L'API renvoie soit un tableau, soit un objet { "0": {...}, "1": {...}, results, stat }.
// Les fichiers *-full.json mélangent parfois des objets et des valeurs de statut.
export function apiRows(json) {
  if (Array.isArray(json)) {
    return json.flatMap((x) => {
      if (!x || typeof x !== "object") return [];
      if ("data" in x && "page" in x) return apiRows(x.data);
      return "id" in x || "object_id" in x ? [x] : apiRows(x);
    });
  }
  if (json && typeof json === "object") {
    return Object.entries(json)
      .filter(([k, v]) => /^\d+$/.test(k) && v && typeof v === "object")
      .map(([, v]) => v);
  }
  return [];
}

export function sectionRow(s, siteId = "main") {
  const rawParent = toInt(s.parent_id) ?? 0;
  return {
    id: toInt(s.id),
    site_id: siteId,
    number: toInt(s.number),
    parent_id: rawParent > 0 ? rawParent : null,
    raw_parent_id: rawParent,
    title: toText(s.title) ?? "",
    description: toText(s.description),
    position: toInt(s.position),
    status: toText(s.status),
    allow_comments: toBool(s.allow_comments),
    type: toInt(s.type),
    type_display: toText(s.type_display),
    type_order: toInt(s.type_order),
    article_count: toInt(s.article_count),
    restriction_preview: toBool(s.restriction_preview),
    restriction_delais: toInt(s.restriction_delais),
    meta_title: toText(s.meta_title),
    meta_keywords: toText(s.meta_keywords),
    modified_date: toTimestamp(s.modified_date),
    url: toText(s.url),
  };
}

// Une rubrique dont le parent n'est pas dans la liste devient une racine.
export function resolveSectionParents(rows) {
  const ids = new Set(rows.map((r) => r.id));
  return rows.map((r) =>
    r.parent_id !== null && !ids.has(r.parent_id) ? { ...r, parent_id: null } : r,
  );
}

const POST_EXTRA_KEYS = ["id_reel", "trackback", "googleamp", "leadin_bgcolor", "leadin_border"];

export function postRow(p, siteId = "main") {
  const extra = {};
  for (const k of POST_EXTRA_KEYS) if (toText(p[k]) !== null) extra[k] = p[k];
  const section = toInt(p.parent_id);
  const folder = toInt(p.folder_id);
  return {
    id: toInt(p.id),
    site_id: siteId,
    number: toInt(p.number),
    type: toText(p.type)?.trim() ?? "article",
    status: toText(p.status)?.trim() ?? "publie",
    title: toText(p.title),
    subtitle: toText(p.subtitle),
    summary: toText(p.summary),
    leadin: toText(p.leadin),
    meta_title: toText(p.meta_title),
    author: toText(p.author),
    owner_id: toInt(p.owner) || null,
    section_id: section || null,
    folder_id: folder || null,
    pub_date: toTimestamp(p.pub_date),
    modified_date: toTimestamp(p.modified_date),
    position: toInt(p.position),
    is_news: toBool(p.is_news),
    allow_comments: toBool(p.allow_comments),
    views: toInt(p.views),
    comment_count: toInt(p.comments),
    article_photo: toText(p.article_photo),
    first_paragraph: toText(p.first_paragraph),
    latitude: toFloat(p.latitude),
    longitude: toFloat(p.longitude),
    url: toText(p.url),
    extra: Object.keys(extra).length ? extra : null,
  };
}

export function paragraphRow(p) {
  const photos = {};
  for (const [k, v] of Object.entries(p)) {
    if (k.startsWith("photo") && toText(v) !== null && v !== "none") photos[k] = v;
  }
  return {
    id: toInt(p.id),
    post_id: toInt(p.parent_id),
    position: toInt(p.position),
    subheading: toText(p.subheading),
    text: toText(p.text),
    html: toText(p.html),
    align: toText(p.align),
    caption: toText(p.caption),
    lien_externe: toText(p.lien_externe),
    lien_externe_type: toText(p.lien_externe_type),
    thumbnail: toText(p.thumbnail),
    bgcolor: toText(p.bgcolor),
    bordure: toText(p.bordure),
    breakafter: toText(p.breakafter),
    photos: Object.keys(photos).length ? photos : null,
  };
}

const COMMENT_TYPES = { "": "article", galerie: "galerie", produit: "produit" };

export function commentRow(c, siteId = "main") {
  const rawType = toText(c.type)?.trim() ?? "";
  return {
    id: toInt(c.id),
    site_id: siteId,
    object_id: toInt(c.object_id),
    object_type: COMMENT_TYPES[rawType] ?? rawType,
    date: toTimestamp(c.date),
    status: toText(c.status),
    username: toText(c.username),
    email: toText(c.email),
    url: toText(c.url),
    comment: toText(c.comment),
    highlight: toBool(c.highlight),
    notify: toBool(c.notify),
    source: toText(c.source),
    user_id: toInt(c.user_id) || null,
    pers_id: toInt(c.pers_id) || null,
    prof_id: toInt(c.prof_id) || null,
    wmaker_site_id: toInt(c.site_id),
  };
}

export function tagLinkRow(t) {
  return {
    object_type: toText(t.type)?.trim() ?? "article",
    object_id: toInt(t.object_id),
    tag: toText(t.tag)?.trim() ?? null,
    parent_id: toInt(t.parent_id),
  };
}

export function galleryRow(g, siteId = "main") {
  return {
    id: toInt(g.id),
    site_id: siteId,
    title: toText(g.title),
    description: toText(g.description),
    status: toText(g.status),
    position: toInt(g.position),
    allow_comments: toBool(g.allow_comments),
  };
}

export function memberRow(u) {
  return {
    id: toInt(u.id),
    group_id: toInt(u.parent_id),
    login: toText(u.login),
    nickname: toText(u.nickname),
    email: toText(u.email),
    status: toText(u.status),
    is_newsletter: toBool(u.is_newsletter),
    reg_date: toTimestamp(u.reg_date),
    last_login: toTimestamp(u.last_login),
    data: u,
  };
}

// authors.json : { author: [{ id, author }] }
export function adminAccountRows(json) {
  const list = Array.isArray(json?.author) ? json.author : apiRows(json);
  return list.map((a) => ({ id: toInt(a.id), name: toText(a.author) }));
}

// ─── Lecture des sauvegardes XML (WXR) ────────────────────────────────────────

const xmlParser = new XMLParser({
  ignoreAttributes: false,
  attributeNamePrefix: "@_",
  cdataPropName: "__cdata",
  parseTagValue: false, // un titre "1999" doit rester un texte
  trimValues: true,
  isArray: (name) => ["item", "category", "wp:category", "wp:comment"].includes(name),
});

export function siteIdFromUrl(baseUrl) {
  const path = new URL(baseUrl).pathname.replace(/^\/+|\/+$/g, "");
  return path === "" ? "main" : path.split("/")[0];
}

export function parseWxr(xmlRaw, sourceFile) {
  const channel = xmlParser.parse(xmlRaw)?.rss?.channel ?? {};
  const baseUrl = toText(channel["wp:base_blog_url"]) ?? toText(channel.link);
  const siteId = siteIdFromUrl(baseUrl);
  const site = { id: siteId, base_url: baseUrl, title: toText(channel.title) };
  const exportedAt = rfc2822ToIso(channel.pubDate);

  const categories = (channel["wp:category"] ?? []).map((c) => ({
    site_id: siteId,
    nicename: toText(c["wp:category_nicename"]),
    name: toText(c["wp:cat_name"]),
    parent_nicename: toText(c["wp:category_parent"]),
  }));

  const items = [];
  const comments = [];
  for (const it of channel.item ?? []) {
    const postId = toInt(it["wp:post_id"]);
    items.push({
      site_id: siteId,
      post_id: postId,
      number: toInt(it["wp:menu_order"]),
      title: toText(it.title),
      link: toText(it.link),
      pub_date: rfc2822ToIso(it["wp:post_date"] ?? it.pubDate),
      creator: toText(it["dc:creator"]),
      contributor: toInt(it["dc:contributor"]),
      status: toText(it["wp:status"]),
      comment_status: toText(it["wp:comment_status"]),
      excerpt_html: toText(it["excerpt:encoded"]),
      content_html: toText(it["content:encoded"]),
      categories: (it.category ?? [])
        .map((c) => toText(c?.["@_nicename"]) ?? toText(c))
        .filter(Boolean),
      source_file: sourceFile,
    });
    for (const c of it["wp:comment"] ?? []) {
      comments.push({
        site_id: siteId,
        id: toInt(c["wp:comment_id"]),
        post_id: toInt(c["wp:comment_parent"]) ?? postId,
        author: toText(c["wp:comment_author"]),
        author_email: toText(c["wp:comment_author_email"]),
        author_url: toText(c["wp:comment_author_url"]),
        date: toTimestamp(c["wp:comment_date"]),
        approved: toBool(c["wp:comment_approved"]),
        type: toText(c["wp:comment_type"]),
        user_id: toInt(c["wp:comment_user_id"]) || null,
        content: toText(c["wp:comment_content"]),
      });
    }
  }
  return { site, exportedAt, categories, items, comments };
}

// Plusieurs exports se recouvrent : on les applique du plus ancien au plus
// récent, et la dernière version d'une ligne l'emporte.
export function mergeWxrExports(exports) {
  const sorted = [...exports].sort((a, b) =>
    String(a.exportedAt ?? "").localeCompare(String(b.exportedAt ?? "")),
  );
  const sites = new Map();
  const categories = new Map();
  const items = new Map();
  const comments = new Map();
  for (const e of sorted) {
    sites.set(e.site.id, e.site);
    for (const c of e.categories) categories.set(`${c.site_id}|${c.nicename}`, c);
    for (const i of e.items) items.set(`${i.site_id}|${i.post_id}`, i);
    for (const c of e.comments) comments.set(`${c.site_id}|${c.id}`, c);
  }
  return {
    sites: [...sites.values()],
    categories: [...categories.values()],
    items: [...items.values()],
    comments: [...comments.values()],
  };
}

// Garde la dernière ligne pour chaque clé.
export function uniqueBy(rows, keyFn) {
  const map = new Map();
  for (const r of rows) map.set(keyFn(r), r);
  return [...map.values()];
}

// ─── Génération SQL ───────────────────────────────────────────────────────────

export function sqlLiteral(v) {
  if (v === null || v === undefined) return "NULL";
  if (typeof v === "boolean") return v ? "TRUE" : "FALSE";
  if (typeof v === "number") return Number.isFinite(v) ? String(v) : "NULL";
  if (Array.isArray(v)) {
    return v.length ? `ARRAY[${v.map(sqlLiteral).join(", ")}]::text[]` : "'{}'::text[]";
  }
  if (typeof v === "object") return `${quote(JSON.stringify(v))}::jsonb`;
  return quote(String(v));
}

// standard_conforming_strings est activé dans le fichier généré :
// seule l'apostrophe est à doubler, les antislashs restent tels quels.
function quote(s) {
  return `'${s.replace(/\u0000/g, "").replace(/'/g, "''")}'`;
}

export function insertSql(table, rows, { batchSize = 500 } = {}) {
  if (!rows.length) return "";
  const columns = Object.keys(rows[0]);
  const parts = [];
  for (let i = 0; i < rows.length; i += batchSize) {
    const values = rows
      .slice(i, i + batchSize)
      .map((r) => `(${columns.map((c) => sqlLiteral(r[c])).join(", ")})`)
      .join(",\n");
    parts.push(`INSERT INTO ${table} (${columns.join(", ")}) VALUES\n${values};\n`);
  }
  return parts.join("\n");
}
