// Appels à l'API apps/api. Les types reprennent ceux de apps/api/src/articles.ts.

export type ArticleSummary = {
  number: number
  title: string | null
  leadin: string | null
  pubDate: string | null
  sectionTitle: string | null
  articlePhoto: string | null
}

export type Article = ArticleSummary & {
  id: number
  type: string
  subtitle: string | null
  author: string | null
  folderTitle: string | null
  tags: string[]
  bodyHtml: string | null
  url: string | null
}

export type ArticlePage = {
  items: ArticleSummary[]
  page: number
  pageSize: number
  total: number
}

export class NotFoundError extends Error {}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(path, { headers: { Accept: 'application/json' } })
  if (res.status === 404) throw new NotFoundError(path)
  if (!res.ok) throw new Error(`${path} : erreur ${res.status}`)
  return res.json() as Promise<T>
}

export const fetchArticles = (page: number) =>
  getJson<ArticlePage>(`/api/articles?page=${page}`)

export const fetchArticle = (number: number) =>
  getJson<Article>(`/api/articles/${number}`)

// Les photos sont encore hébergées par Wmaker. Wmaker met "none" quand il n'y en a pas.
export function photoUrl(photo: string | null, format: 'imagette' | 'default' = 'imagette') {
  if (!photo || photo === 'none') return null
  return `https://www.wegofunk.com/photo/art/${format}/${encodeURIComponent(photo)}`
}

export function formatDate(iso: string | null) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
}
