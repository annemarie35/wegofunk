// Le serveur hapi, sans connexion à la base : le dépôt d'articles est injecté,
// ce qui permet de le tester avec server.inject() et un faux dépôt.

import Hapi from "@hapi/hapi";
import Boom from "@hapi/boom";
import type { ArticleRepository } from "./articles.ts";

export const PAGE_SIZE = 20;
const MAX_PAGE = 10_000;

export type ServerOptions = {
  articles: ArticleRepository;
  host?: string;
  port?: number;
};

// Un entier strictement positif, écrit uniquement avec des chiffres.
export function parsePositiveInt(value: unknown, max = Number.MAX_SAFE_INTEGER): number | null {
  if (typeof value !== "string" || !/^\d{1,9}$/.test(value)) return null;
  const n = Number(value);
  return n >= 1 && n <= max ? n : null;
}

export async function createServer({ articles, host, port }: ServerOptions) {
  const server = Hapi.server({ host, port, routes: { cors: false } });

  server.route({
    method: "GET",
    path: "/api/health",
    handler: () => ({ status: "ok" }),
  });

  server.route({
    method: "GET",
    path: "/api/articles",
    handler: async (request) => {
      const raw = request.query.page ?? "1";
      const page = parsePositiveInt(raw, MAX_PAGE);
      if (page === null) throw Boom.badRequest("page doit être un entier positif");
      return articles.list(page, PAGE_SIZE);
    },
  });

  server.route({
    method: "GET",
    path: "/api/articles/{number}",
    handler: async (request) => {
      const number = parsePositiveInt(request.params.number);
      if (number === null) throw Boom.badRequest("le numéro d'article doit être un entier positif");
      const article = await articles.findByNumber(number);
      if (!article) throw Boom.notFound("article introuvable");
      return article;
    },
  });

  await server.initialize();
  return server;
}
