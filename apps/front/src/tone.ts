// Une couleur de pastille stable par rubrique : la même rubrique a toujours la même couleur.
export function toneOf(label: string | null): string {
  if (!label) return '0'
  let h = 0
  for (const c of label) h = (h * 31 + c.charCodeAt(0)) >>> 0
  return String(h % 4)
}
