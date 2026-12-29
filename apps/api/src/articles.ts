// Accès aux articles de la base wmaker (vue wmaker.article).
// Seuls les articles publiés, de type article ou lien, sont servis.
// Les brèves ont une autre adresse (/notes/…_b<id>.html) : elles viendront plus tard.

import type { Pool } from "pg";

export type ArticleSummary = {
  number: number;
  title: string | null;
  leadin: string | null;
  pubDate: string | null;
  sectionTitle: string | null;
  articlePhoto: string | null;
};

export type Article = ArticleSummary & {
  id: number;
  type: string;
  subtitle: string | null;
  author: string | null;
  folderTitle: string | null;
  tags: string[];
  bodyHtml: string | null;
  url: string | null;
};

export type ArticlePage = {
  items: ArticleSummary[];
  page: number;
  pageSize: number;
  total: number;
};

export type ArticleRepository = {
  list(page: number, pageSize: number): Promise<ArticlePage>;
  findByNumber(number: number): Promise<Article | null>;
};

// Un article sans numéro n'a pas d'adresse : il est écarté.
export const PUBLISHED = `site_id = 'main' AND status = 'publie' AND type IN ('article', 'lien') AND number IS NOT NULL`;

const SUMMARY_COLUMNS = `
  number,
  title,
  leadin,
  to_char(pub_date, 'YYYY-MM-DD"T"HH24:MI:SS') AS "pubDate",
  section_title AS "sectionTitle",
  article_photo AS "articlePhoto"`;

export function createPgArticleRepository(pool: Pool): ArticleRepository {
  return {
    async list(page, pageSize) {
      const offset = (page - 1) * pageSize;
      const [rows, count] = await Promise.all([
        pool.query<ArticleSummary>(
          `SELECT ${SUMMARY_COLUMNS}
             FROM wmaker.article
            WHERE ${PUBLISHED}
            ORDER BY pub_date DESC NULLS LAST, number DESC
            LIMIT $1 OFFSET $2`,
          [pageSize, offset],
        ),
        pool.query<{ total: number }>(
          `SELECT count(*)::int AS total FROM wmaker.article WHERE ${PUBLISHED}`,
        ),
      ]);
      return { items: rows.rows, page, pageSize, total: count.rows[0]?.total ?? 0 };
    },

    async findByNumber(number) {
      const result = await pool.query<Article>(
        `SELECT ${SUMMARY_COLUMNS},
                id::int AS id,
                type,
                subtitle,
                author,
                folder_title AS "folderTitle",
                COALESCE(tags, '{}') AS tags,
                body_html AS "bodyHtml",
                url
           FROM wmaker.article
          WHERE ${PUBLISHED} AND number = $1
          LIMIT 1`,
        [number],
      );
      return result.rows[0] ?? null;
    },
  };
}
