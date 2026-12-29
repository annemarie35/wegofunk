// Les grandes rubriques du magazine (section racine, parent_id = 0), par nombre d'articles publiés.
// Les couleurs suivent la ligne de la bannière historique : olive, ambre, violet, noir, rouge.
// `number` est celui de l'ancienne URL …_r<number>.html, pour brancher plus tard les pages de rubrique.

export type Rubric = { label: string; number: number; tone: 'olive' | 'amber' | 'purple' | 'ink' | 'red' }

export const RUBRICS: Rubric[] = [
  { label: 'Chroniques', number: 4, tone: 'olive' },
  { label: 'News', number: 46, tone: 'amber' },
  { label: 'Le son du jour', number: 92, tone: 'olive' },
  { label: 'Articles', number: 5, tone: 'purple' },
  { label: 'Interviews', number: 6, tone: 'ink' },
  { label: 'Playlists & mixes', number: 27, tone: 'red' },
  { label: 'Les blogs', number: 84, tone: 'purple' },
  { label: 'What the funk', number: 20, tone: 'olive' },
  { label: "WGF Dj's", number: 85, tone: 'amber' },
]
