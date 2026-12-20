import type {
  AssistantState,
  Confirmation,
  Entry,
  EventMessage,
  Latency,
  Meta,
  ServerMessage,
  Stats,
  ToolItem,
} from './protocol'

const MAX_ENTRIES = 200
const MAX_TOOLS = 40

export interface HudState {
  online: boolean
  state: AssistantState
  private: boolean
  loading: string | null
  meta: Meta | null
  entries: Entry[]
  partial: string
  tools: ToolItem[]
  confirmation: Confirmation | null
  latency: Latency
  stats: Stats | null
  rejected: string | null
}

export const initial: HudState = {
  online: false,
  state: 'idle',
  private: false,
  loading: null,
  meta: null,
  entries: [],
  partial: '',
  tools: [],
  confirmation: null,
  latency: {},
  stats: null,
  rejected: null,
}

export type Action = ServerMessage | { type: 'offline' } | { type: 'dismiss' }

export function reduce(s: HudState, m: Action): HudState {
  switch (m.type) {
    case 'snapshot': {
      const { type: _type, ...snapshot } = m
      return { ...s, ...snapshot, online: true, rejected: null }
    }
    case 'stats': {
      const { type: _type, ...stats } = m
      return { ...s, stats }
    }
    case 'rejected':
      return { ...s, rejected: m.reason }
    case 'dismiss':
      return { ...s, rejected: null }
    case 'offline':
      return { ...s, online: false, state: 'idle', partial: '', confirmation: null, stats: null }
    case 'event':
      return reduceEvent(m.latency ? { ...s, latency: m.latency } : s, m)
  }
}

function reduceEvent(s: HudState, m: EventMessage): HudState {
  const add = (role: Entry['role'], text: string): HudState => {
    if (!text.trim()) return s
    const entry = { id: `${m.data.ts}-${role}`, role, text, ts: m.data.ts }
    return { ...s, entries: [...s.entries, entry].slice(-MAX_ENTRIES) }
  }
  switch (m.event) {
    case 'StateChanged': {
      // scaduta o annullata: nessun ConfirmationResolved, ma lo stato cambia
      const closed = m.data.old === 'awaiting_confirmation'
      return { ...s, state: m.data.new, confirmation: closed ? null : s.confirmation }
    }
    case 'PrivacyChanged':
      return { ...s, private: m.data.on }
    case 'UserTextInput':
    case 'TranscriptReady':
      if (!m.data.text.trim()) return s
      return { ...add('user', m.data.text), partial: '', latency: {}, rejected: null }
    case 'AssistantTextDelta':
      return { ...s, partial: s.partial + m.data.text }
    case 'AssistantMessage':
      return { ...add('assistant', m.data.text), partial: '' }
    case 'SpeakRequest':
      return add('notice', m.data.text)
    case 'ProactiveNotice':
      return add('notice', `${m.data.title}: ${m.data.body}`)
    case 'ErrorOccurred':
      return add('error', m.data.message)
    case 'ToolCallRequested': {
      const { call_id, tool, args, ts } = m.data
      return { ...s, tools: [...s.tools, { call_id, tool, args, ts, result: null }].slice(-MAX_TOOLS) }
    }
    case 'ToolCallCompleted': {
      const { call_id, result } = m.data
      return { ...s, tools: s.tools.map((t) => (t.call_id === call_id ? { ...t, result } : t)) }
    }
    case 'ConfirmationRequired':
      return { ...s, confirmation: m.data }
    case 'ConfirmationResolved':
      return { ...s, confirmation: null }
    case 'AudioLevel': // ad alta frequenza: va dritto al nucleo, senza passare da React
    case 'PlaybackStarted':
    case 'BargeIn':
      return s
  }
}
