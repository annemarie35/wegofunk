// Le pool de connexions PostgreSQL.

import pg from "pg";

export function createPool(connectionString: string, log: (message: string) => void = console.error) {
  const pool = new pg.Pool({ connectionString, max: 5 });
  // Sans écouteur, une connexion inactive coupée (redémarrage de PostgreSQL) ferait planter le processus.
  // Le pool remplace la connexion perdue à la requête suivante.
  pool.on("error", (err) => log(`Connexion PostgreSQL perdue : ${err.message}`));
  return pool;
}
