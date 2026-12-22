import type { Entry, ToolItem } from './protocol'

export interface Turn {
  question: Entry | null
  reply: Entry | null
  tools: ToolItem[]
}

/** Scambio in corso: ultima richiesta, ultima risposta e strumenti usati da allora. */
export function currentTurn(entries: Entry[], tools: ToolItem[]): Turn {
  const at = entries.findLastIndex((e) => e.role === 'user')
  const question = entries[at] ?? null
  const last = entries.at(-1) ?? null
  const since = question ? Date.parse(question.ts) : Infinity
  return {
    question,
    reply: last === question ? null : last,
    tools: tools.filter((t) => Date.parse(t.ts) >= since),
  }
}
