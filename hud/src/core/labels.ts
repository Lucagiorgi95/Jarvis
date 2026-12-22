import type { AssistantState, Stats, ToolItem } from './protocol'

export const STATE_LABEL: Record<AssistantState, string> = {
  idle: 'In attesa',
  listening: 'La ascolto',
  transcribing: 'Trascrivo',
  thinking: 'Ci penso',
  acting: 'Al lavoro',
  awaiting_confirmation: 'Attendo conferma',
  speaking: 'Rispondo',
  follow_up: 'Dica pure',
}

const TOOL_LABEL: Record<string, string> = {
  calculate: 'Calcolo',
  start_timer: 'Nuovo timer',
  list_timers: 'Timer attivi',
  cancel_timer: 'Annulla timer',
  add_reminder: 'Nuovo promemoria',
  list_reminders: 'Promemoria in programma',
  cancel_reminder: 'Annulla promemoria',
  get_system_info: 'Stato del computer',
  get_datetime: 'Data e ora',
  web_search: 'Ricerca sul web',
}

export function toolLabel(tool: string): string {
  const words = tool.replaceAll('_', ' ')
  return TOOL_LABEL[tool] ?? words.charAt(0).toUpperCase() + words.slice(1)
}

export function clock(ts: string): string {
  return new Date(ts).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })
}

export function seconds(ms: number): string {
  return `${(ms / 1000).toLocaleString('it-IT', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`
}

/** "chiamare Marco, 18:00": i valori bastano, i nomi dei parametri sono in inglese. */
export function argsText(args: Record<string, unknown>): string {
  return Object.values(args)
    .filter((v) => v !== null && v !== '')
    .map((v) => (typeof v === 'object' ? JSON.stringify(v) : String(v)))
    .join(', ')
}

export function status(item: ToolItem): 'running' | 'ok' | 'failed' {
  if (!item.result) return 'running'
  return item.result.ok ? 'ok' : 'failed'
}

export function outcome(item: ToolItem, waiting?: string): string {
  if (!item.result) return item.call_id === waiting ? 'Attende la Sua conferma' : 'In corso…'
  if (item.result.ok && item.tool === 'calculate') {
    const sum = argsText(item.args).replace(/\s*([*/+-])\s*/g, ' $1 ').replaceAll('*', '×').replaceAll('.', ',')
    return `${sum} = ${item.result.content}`
  }
  if (item.result.ok) return item.result.content || 'Fatto'
  return `Non eseguito: ${item.result.error ?? 'errore'}`
}

/** Quello che può rallentare Jarvis: si mostra da solo, senza aprire il pannello. */
export function strain(stats: Stats | null): string | null {
  if (!stats) return null
  if (stats.model.others.length > 0) return 'GPU condivisa con un altro modello'
  const ram = Math.round((stats.ram_used_gb / stats.ram_total_gb) * 100)
  if (ram >= 90) return `Memoria al ${ram}%`
  return stats.disk_free_gb / stats.disk_total_gb <= 0.1 ? 'Disco quasi pieno' : null
}
