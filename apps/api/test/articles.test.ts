import { strict as assert } from "node:assert";
import { describe, it } from "node:test";
import type { Pool } from "pg";
import { createPgArticleRepository, PUBLISHED } from "../src/articles.ts";
import { createPool } from "../src/db.ts";

// Un faux pool qui enregistre les requêtes au lieu de les envoyer à PostgreSQL.
function recordingPool(rows: unknown[] = []) {
  const queries: string[] = [];
  const pool = {
    async query(text: string) {
      queries.push(text);
      return { rows: text.includes("count(*)") ? [{ total: rows.length }] : rows };
    },
  } as unknown as Pool;
  return { pool, queries };
}

describe("dépôt d'articles PostgreSQL", () => {
  it("écarte les articles sans numéro", () => {
    assert.match(PUBLISHED, /number IS NOT NULL/);
  });

  it("applique le filtre des articles publiés à la liste et au total", async () => {
    const { pool, queries } = recordingPool();
    await createPgArticleRepository(pool).list(1, 20);
    assert.equal(queries.length, 2);
    for (const q of queries) assert.ok(q.includes(PUBLISHED), q);
  });

  it("applique le filtre à la recherche par numéro", async () => {
    const { pool, queries } = recordingPool();
    assert.equal(await createPgArticleRepository(pool).findByNumber(4171), null);
    assert.ok(queries[0]?.includes(PUBLISHED));
  });
});

describe("pool PostgreSQL", () => {
  it("survit à une connexion perdue au lieu de planter", async () => {
    const logged: string[] = [];
    const pool = createPool("postgresql://localhost:1/inutilise", (m) => logged.push(m));
    assert.equal(pool.listenerCount("error"), 1);
    pool.emit("error", new Error("terminating connection"));
    assert.deepEqual(logged, ["Connexion PostgreSQL perdue : terminating connection"]);
    await pool.end();
  });
});
