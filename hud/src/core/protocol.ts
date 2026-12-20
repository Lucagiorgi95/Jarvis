// Messaggi del WebSocket: allineati a jarvis/api/view.py e jarvis/api/hub.py.

export type AssistantState =
  | 'idle'
  | 'listening'
  | 'transcribing'
  | 'thinking'
  | 'acting'
  | 'awaiting_confirmation'
  | 'speaking'
  | 'follow_up'

export interface Entry {
  id: string
  role: 'user' | 'assistant' | 'notice' | 'error'
  text: string
  ts: string
}

export interface ToolResult {
  ok: boolean
  content: string
  error: string | null
  untrusted: boolean
}

export interface ToolItem {
  call_id: string
  tool: string
  args: Record<string, unknown>
  ts: string
  result: ToolResult | null
}

export interface Confirmation {
  call_id: string
  summary: string
  level: number
  timeout_s: number
  ts: string
}

export interface Latency {
  text_ms?: number
  audio_ms?: number
}

export interface Meta {
  name: string
  user_title: string
  voice: boolean
  tools: { name: string; description: string; level: number }[]
}

export interface Stats {
  cpu: number
  ram_used_gb: number
  ram_total_gb: number
  disk_free_gb: number
  disk_total_gb: number
  model: { name: string; loaded: boolean | null; vram_gb: number | null; others: string[] }
}

export interface Snapshot {
  type: 'snapshot'
  state: AssistantState
  private: boolean
  loading: string | null
  meta: Meta
  entries: Entry[]
  partial: string
  tools: ToolItem[]
  confirmation: Confirmation | null
  latency: Latency
}

interface Base {
  ts: string
  turn_id: string | null
}

/** Dati di ogni evento pubblico (vedi PUBLIC_EVENTS). */
export interface EventData {
  StateChanged: Base & { old: AssistantState; new: AssistantState }
  PrivacyChanged: Base & { on: boolean }
  AudioLevel: Base & { source: 'mic' | 'speaker'; level: number }
  UserTextInput: Base & { text: string }
  TranscriptReady: Base & { text: string }
  AssistantTextDelta: Base & { text: string }
  AssistantMessage: Base & { text: string }
  SpeakRequest: Base & { text: string }
  ProactiveNotice: Base & { title: string; body: string }
  ErrorOccurred: Base & { module: string; message: string }
  ToolCallRequested: Base & { call_id: string; tool: string; args: Record<string, unknown> }
  ToolCallCompleted: Base & { call_id: string; result: ToolResult }
  ConfirmationRequired: Base & Confirmation
  ConfirmationResolved: Base & { call_id: string; approved: boolean }
  PlaybackStarted: Base
  BargeIn: Base
}

export type EventMessage = {
  [K in keyof EventData]: { type: 'event'; event: K; data: EventData[K]; latency?: Latency }
}[keyof EventData]

export type ServerMessage =
  | Snapshot
  | EventMessage
  | ({ type: 'stats' } & Stats)
  | { type: 'rejected'; reason: string }

export type Command =
  | { type: 'text'; text: string }
  | { type: 'confirm'; call_id: string; approved: boolean; pin?: string }
  | { type: 'privacy'; on: boolean }
  | { type: 'cancel' }
  | { type: 'listen' }
