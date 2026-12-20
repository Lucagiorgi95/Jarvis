import type { AssistantState } from './protocol'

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
