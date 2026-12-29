// Configuration lue dans l'environnement (chargé par direnv depuis .envrc).

export type Config = {
  host: string;
  port: number;
  databaseUrl: string;
};

export function loadConfig(env: NodeJS.ProcessEnv = process.env): Config {
  const databaseUrl = env.DATABASE_URL;
  if (!databaseUrl) {
    throw new Error("DATABASE_URL manquant : voir .envrc.example");
  }
  const port = Number(env.API_PORT ?? 3000);
  if (!Number.isInteger(port) || port <= 0) {
    throw new Error(`API_PORT invalide : ${env.API_PORT}`);
  }
  return {
    // Par défaut, l'API n'écoute que sur la machine locale.
    host: env.API_HOST ?? "127.0.0.1",
    port,
    databaseUrl,
  };
}
