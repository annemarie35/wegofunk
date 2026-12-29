import { strict as assert } from "node:assert";
import { describe, it } from "node:test";
import type { Article, ArticlePage, ArticleRepository } from "../src/articles.ts";
import { createServer, PAGE_SIZE, parsePositiveInt } from "../src/server.ts";

const melvin: Article = {
  id: 59091081,
  number: 4171,
  type: "article",
  title: "Les mille vies de Melvin",
  subtitle: null,
  leadin: "Texte",
  author: null,
  pubDate: "2011-02-23T17:39:00",
  sectionTitle: "INTERVIEWS",
  folderTitle: "Blaxploitation / BO",
  articlePhoto: "59091081-43488166.jpg",
  tags: ["Melvin Van Peebles", "Stax"],
  bodyHtml: "<div class=\"texte\">…</div>",
  url: "https://www.wegofunk.com/Les-mille-vies-de-Melvin_a4171.html",
};

function fakeRepository() {
  const calls: Array<[string, unknown[]]> = [];
  const repo: ArticleRepository = {
    async list(page, pageSize): Promise<ArticlePage> {
      calls.push(["list", [page, pageSize]]);
      return { items: [melvin], page, pageSize, total: 1 };
    },
    async findByNumber(number) {
      calls.push(["findByNumber", [number]]);
      return number === 4171 ? melvin : null;
    },
  };
  return { repo, calls };
}

describe("parsePositiveInt", () => {
  it("accepte un entier positif écrit en chiffres", () => {
    assert.equal(parsePositiveInt("4171"), 4171);
  });

  it("refuse le reste", () => {
    for (const value of ["0", "-1", "1.5", "1e3", " 1", "abc", "", "9999999999", undefined]) {
      assert.equal(parsePositiveInt(value), null, `valeur ${String(value)}`);
    }
    assert.equal(parsePositiveInt("11", 10), null);
  });
});

describe("API", () => {
  it("répond à /api/health", async () => {
    const server = await createServer({ articles: fakeRepository().repo });
    const res = await server.inject("/api/health");
    assert.equal(res.statusCode, 200);
    assert.deepEqual(res.result, { status: "ok" });
  });

  it("liste les articles, page 1 par défaut", async () => {
    const { repo, calls } = fakeRepository();
    const server = await createServer({ articles: repo });
    const res = await server.inject("/api/articles");
    assert.equal(res.statusCode, 200);
    assert.deepEqual(calls, [["list", [1, PAGE_SIZE]]]);
    assert.equal((res.result as ArticlePage).items[0]?.number, 4171);
  });

  it("transmet la page demandée", async () => {
    const { repo, calls } = fakeRepository();
    const server = await createServer({ articles: repo });
    await server.inject("/api/articles?page=3");
    assert.deepEqual(calls, [["list", [3, PAGE_SIZE]]]);
  });

  it("refuse une page invalide sans interroger la base", async () => {
    const { repo, calls } = fakeRepository();
    const server = await createServer({ articles: repo });
    for (const page of ["0", "abc", "1;DROP", "100000"]) {
      const res = await server.inject(`/api/articles?page=${encodeURIComponent(page)}`);
      assert.equal(res.statusCode, 400, `page ${page}`);
    }
    assert.deepEqual(calls, []);
  });

  it("renvoie un article par son numéro", async () => {
    const server = await createServer({ articles: fakeRepository().repo });
    const res = await server.inject("/api/articles/4171");
    assert.equal(res.statusCode, 200);
    assert.equal((res.result as Article).title, "Les mille vies de Melvin");
  });

  it("répond 404 pour un article inconnu", async () => {
    const server = await createServer({ articles: fakeRepository().repo });
    const res = await server.inject("/api/articles/1");
    assert.equal(res.statusCode, 404);
  });

  it("répond 400 pour un numéro invalide", async () => {
    const { repo, calls } = fakeRepository();
    const server = await createServer({ articles: repo });
    const res = await server.inject("/api/articles/abc");
    assert.equal(res.statusCode, 400);
    assert.deepEqual(calls, []);
  });
});
