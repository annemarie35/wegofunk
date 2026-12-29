// Point d'entrée : relie la configuration, la base et le serveur, puis démarre.

import closeWithGrace from "close-with-grace";
import pg from "pg";
import { createPgArticleRepository } from "./articles.ts";
import { loadConfig } from "./config.ts";
import { createServer } from "./server.ts";

const config = loadConfig();
const pool = new pg.Pool({ connectionString: config.databaseUrl, max: 5 });

const server = await createServer({
  articles: createPgArticleRepository(pool),
  host: config.host,
  port: config.port,
});

await server.start();
console.log(`API prête sur ${server.info.uri}`);

closeWithGrace({ delay: 10_000 }, async ({ signal, err }) => {
  if (err) console.error("Arrêt après une erreur :", err);
  else console.log(`${signal} reçu, arrêt de l'API…`);
  await server.stop({ timeout: 5_000 });
  await pool.end();
});
