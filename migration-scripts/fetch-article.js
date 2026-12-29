/**
 * Agent de récupération d'un article complet depuis l'API WMaker.
 *
 * Usage :
 *   node migration-scripts/fetch-article.js <post_id>
 *
 * Résultat :
 *   data/articles/<post_id>/post-get.json
 *   data/articles/<post_id>/paragraph-getAll.json
 *
 * Prérequis :
 *   WM_API_SECRET doit être défini dans l'environnement pour les méthodes
 *   dont la signature n'est pas encore connue (post.get, paragraph.getAll).
 *
 *   Exemple :
 *     WM_API_SECRET=xxx node migration-scripts/fetch-article.js 59091081
 */

import { mkdirSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { callApi } from "./wm-api.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const OUTPUT_BASE = join(__dirname, "../data/articles");

async function fetchArticle(postId) {
  console.log(`⟳  Récupération de l'article ${postId}…`);

  const [post, paragraphs] = await Promise.all([
    callApi("post.get", { id: postId, get_photos: true }),
    callApi("paragraph.getAll", { parent_id: postId, get_photos: true }),
  ]);

  if (post.stat !== "ok") {
    throw new Error(`post.get a échoué : ${JSON.stringify(post)}`);
  }

  const outDir = join(OUTPUT_BASE, postId);
  mkdirSync(outDir, { recursive: true });

  writeFileSync(
    join(outDir, "post-get.json"),
    JSON.stringify(post, null, 2),
    "utf8"
  );
  writeFileSync(
    join(outDir, "paragraph-getAll.json"),
    JSON.stringify(paragraphs, null, 2),
    "utf8"
  );

  console.log(`✓  Sauvegardé dans data/articles/${postId}/`);
  return { post, paragraphs };
}

// --- Point d'entrée ---
const postId = process.argv[2];

if (!postId) {
  console.error(
    "Usage : node migration-scripts/fetch-article.js <post_id>\n" +
      "La liste des ids publiés est dans : data/from-api-wmaker/posts/post-ids.csv"
  );
  process.exit(1);
}

fetchArticle(postId).catch((err) => {
  console.error("Erreur :", err.message);
  process.exit(1);
});