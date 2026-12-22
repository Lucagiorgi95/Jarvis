import { describe, expect, it } from 'vitest'
import { ease, radius, sphere } from './field'
import type { EventMessage, Snapshot } from './protocol'
import { outcome, strain } from './labels'
import { currentTurn } from './turn'
import { initial, reduce, type Action, type HudState } from './store'

const base = { ts: '2026-12-20T18:00:00Z', turn_id: null }
const event = (name: EventMessage['event'], data: object) =>
  ({ type: 'event', event: name, data: { ...base, ...data } }) as EventMessage
const run = (messages: Action[], from: HudState = initial) => messages.reduce(reduce, from)

const snapshot: Snapshot = {
  type: 'snapshot',
  state: 'idle',
  private: false,
  loading: null,
  meta: { name: 'Jarvis', user_title: 'Signore', voice: true, tools: [] },
  entries: [],
  partial: '',
  tools: [],
  confirmation: null,
  latency: {},
}

describe('store', () => {
  it('compone la risposta in streaming e la chiude senza duplicati', () => {
    const open = run([
      snapshot,
      event('UserTextInput', { text: 'ciao' }),
      event('AssistantTextDelta', { text: 'Buon' }),
      event('AssistantTextDelta', { text: 'giorno' }),
    ])
    expect(open.partial).toBe('Buongiorno')
    const done = reduce(open, event('AssistantMessage', { text: 'Buongiorno' }))
    expect(done.partial).toBe('')
    expect(done.entries.map((e) => e.text)).toEqual(['ciao', 'Buongiorno'])
  })

  it('associa il risultato alla chiamata giusta', () => {
    const call = (id: string) => event('ToolCallRequested', { call_id: id, tool: 'x', args: {} })
    const result = { ok: true, content: '63', error: null, untrusted: false }
    const end = event('ToolCallCompleted', { call_id: 'a', result })
    const s = run([snapshot, call('a'), call('b'), end])
    expect(s.tools.map((t) => t.result?.content)).toEqual(['63', undefined])
  })

  it('toglie la conferma se scade, se si risponde o se cade il collegamento', () => {
    const ask = { call_id: 'c', summary: 'x', level: 2, timeout_s: 20 }
    const asked = run([snapshot, event('ConfirmationRequired', ask)])
    expect(asked.confirmation?.call_id).toBe('c')
    const expired = event('StateChanged', { old: 'awaiting_confirmation', new: 'acting' })
    const answered = event('ConfirmationResolved', { call_id: 'c', approved: true })
    for (const end of [expired, answered, { type: 'offline' } as const]) {
      expect(reduce(asked, end).confirmation).toBeNull()
    }
  })

  it('al ricollegamento lo snapshot sostituisce tutto', () => {
    const stale = run([snapshot, event('AssistantTextDelta', { text: 'a metà' }), { type: 'offline' }])
    expect(stale.online).toBe(false)
    expect(reduce(stale, snapshot)).toMatchObject({ online: true, partial: '', entries: [] })
  })
})

describe('nucleo', () => {
  it('ha i punti sulla sfera unitaria, fermi senza onde', () => {
    const p = sphere(100)
    for (let i = 0; i < 100; i++) {
      expect(Math.hypot(...p.subarray(i * 3, i * 3 + 3))).toBeCloseTo(1, 4)
    }
    expect(radius(0.3, 1, 5, 0, 0)).toBe(1)
  })

  it('si muove allo stesso modo a 30 e a 60 fps', () => {
    const twice = ease(ease(0, 1, 1 / 60, 4), 1, 1 / 60, 4)
    expect(twice).toBeCloseTo(ease(0, 1, 1 / 30, 4), 10)
  })
})

describe('scambio in corso', () => {
  const at = (s: number) => `2026-12-20T18:00:0${s}Z`
  const entry = (role: 'user' | 'assistant' | 'notice', s: number) => ({ id: `${s}`, role, text: role, ts: at(s) })
  const tool = (id: string, s: number) => ({ call_id: id, tool: 'x', args: {}, ts: at(s), result: null })

  it('mostra solo la risposta e gli strumenti dopo l\'ultima richiesta', () => {
    const entries = [entry('user', 0), entry('assistant', 2), entry('user', 4)]
    const tools = [tool('vecchio', 1), tool('nuovo', 5)]
    const open = currentTurn(entries, tools)
    expect(open.reply).toBeNull()
    expect(open.tools.map((t) => t.call_id)).toEqual(['nuovo'])
    expect(currentTurn([...entries, entry('assistant', 6)], tools).reply?.id).toBe('6')
  })

  it('senza richieste mostra l\'ultimo avviso', () => {
    expect(currentTurn([], [])).toEqual({ question: null, reply: null, tools: [] })
    expect(currentTurn([entry('notice', 1)], [tool('a', 2)])).toMatchObject({ question: null, reply: { id: '1' }, tools: [] })
  })

  it('distingue in corso, in attesa e fallito', () => {
    expect(outcome(tool('a', 1))).toBe('In corso…')
    expect(outcome(tool('a', 1), 'a')).toBe('Attende la Sua conferma')
    const result = { ok: false, content: '', error: 'no', untrusted: false }
    expect(outcome({ ...tool('a', 1), result })).toBe('Non eseguito: no')
    const sum = { ...tool('a', 1), tool: 'calculate', args: { expression: '250*0.18' } }
    expect(outcome({ ...sum, result: { ...result, ok: true, content: '45' } })).toBe('250 × 0,18 = 45')
  })

  it('segnala il computer sotto sforzo', () => {
    const stats = {
      cpu: 5, ram_used_gb: 8, ram_total_gb: 16, disk_free_gb: 500, disk_total_gb: 900,
      model: { name: 'm', loaded: true, vram_gb: 7, others: [] },
    }
    expect(strain(stats)).toBeNull()
    expect(strain({ ...stats, ram_used_gb: 15 })).toBe('Memoria al 94%')
  })
})
