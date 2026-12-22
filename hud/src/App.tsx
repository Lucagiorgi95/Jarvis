import { useCallback, useState } from 'react'
import { Activity } from './components/Activity'
import { Composer } from './components/Composer'
import { Confirm } from './components/Confirm'
import { Conversation } from './components/Conversation'
import { Core } from './components/Core'
import { ActivityIcon, MicIcon, MicOffIcon, TalkIcon } from './components/icons'
import { Examples } from './components/Examples'
import { Exchange } from './components/Exchange'
import { System } from './components/System'
import type { LookName } from './core/field'
import { STATE_LABEL, strain } from './core/labels'
import type { HudState } from './core/store'
import { currentTurn } from './core/turn'
import { useJarvis } from './core/useJarvis'

function lookOf(hud: HudState): LookName {
  if (!hud.online || hud.loading) return 'offline'
  return hud.private && hud.state === 'idle' ? 'private' : hud.state
}

function headline(hud: HudState, look: LookName): string {
  if (look === 'offline') return hud.online ? 'Avvio' : 'Non collegato'
  return look === 'private' ? 'Modalità privata' : STATE_LABEL[look]
}

function hint(hud: HudState): string {
  if (!hud.online) return 'Jarvis è spento o si sta riavviando: mi ricollego da solo'
  if (hud.loading) return hud.loading
  if (hud.private) return 'Il microfono è spento. Può comunque scrivere'
  if (hud.state === 'listening') return 'Parli pure. Esc per annullare'
  if (hud.state !== 'idle') return ''
  return hud.meta?.voice ? 'Dica "Hey Jarvis" o prema la barra spaziatrice' : 'Scriva qui sotto'
}

export function App() {
  const { hud, level, send, dismiss } = useJarvis()
  const [open, setOpen] = useState({ talk: false, side: false })
  const look = lookOf(hud)
  const ready = look !== 'offline'
  const voice = hud.meta?.voice ?? false
  const listening = hud.state === 'listening' || hud.state === 'follow_up'
  const busy = hud.state !== 'idle' && !listening
  const request = hud.confirmation

  const say = useCallback((text: string) => send({ type: 'text', text }), [send])
  const listen = useCallback(() => {
    send({ type: 'listen' })
  }, [send])
  const stop = useCallback(() => {
    send({ type: 'cancel' })
  }, [send])

  const toggle = (side: keyof typeof open) => {
    // sotto i 1400 px due pannelli non lasciano spazio al centro: uno per volta
    const wide = window.matchMedia('(min-width: 1400px)').matches
    setOpen((now) => ({ ...(wide ? now : { talk: false, side: false }), [side]: !now[side] }))
  }
  const turn = currentTurn(hud.entries, hud.tools)
  const warning = strain(hud.stats)
  const working = hud.state === 'thinking' || hud.state === 'acting'

  return (
    <div className="app">
      <header className="bar">
        <h1>{hud.meta?.name ?? 'Jarvis'}</h1>
        {warning && <p className="warning">{warning}</p>}
        <nav aria-label="Pannelli">
          <button type="button" aria-expanded={open.talk} aria-controls="talk" onClick={() => { toggle('talk') }}>
            <TalkIcon />
            <span>Conversazione</span>
          </button>
          <button type="button" aria-expanded={open.side} aria-controls="side" onClick={() => { toggle('side') }}>
            <ActivityIcon />
            <span>Attività</span>
          </button>
          {voice && hud.online && (
            <button
              type="button"
              className={hud.private ? 'privacy on' : 'privacy'}
              aria-pressed={hud.private}
              disabled={!ready}
              onClick={() => {
                send({ type: 'privacy', on: !hud.private })
              }}
            >
              {hud.private ? <MicOffIcon /> : <MicIcon />}
              <span>{hud.private ? 'Microfono spento' : 'Microfono acceso'}</span>
            </button>
          )}
        </nav>
      </header>

      <Core look={look} level={level} request={request} />

      <main className="now">
        {request ? (
          <Confirm
            key={request.call_id}
            request={request}
            rejected={hud.rejected}
            onAnswer={(approved, pin) => {
              dismiss()
              send({ type: 'confirm', call_id: request.call_id, approved, pin })
            }}
          />
        ) : (
          <>
            <p className={`state ${look}`} role="status">
              {headline(hud, look)}
              <span className="hint">{hint(hud)}</span>
            </p>
            {hud.entries.length === 0 && !hud.partial ? (
              ready && <Examples onPick={say} />
            ) : (
              <Exchange turn={turn} partial={hud.partial} busy={working} />
            )}
          </>
        )}
      </main>

      <footer>
        {hud.rejected && !request && (
          <p className="warning" role="alert">
            {hud.rejected}
            <button type="button" onClick={dismiss}>
              Chiudi
            </button>
          </p>
        )}
        <Composer
          disabled={!ready}
          busy={busy}
          canListen={voice && !hud.private}
          listening={listening}
          placeholder={ready ? 'Scriva a Jarvis' : 'Un momento…'}
          onSend={say}
          onListen={listen}
          onStop={stop}
        />
      </footer>

      {open.talk && (
        <aside id="talk" className="drawer left" aria-label="Conversazione">
          <h2>Conversazione</h2>
          <Conversation entries={hud.entries} />
        </aside>
      )}
      {open.side && (
        <aside id="side" className="drawer right" aria-label="Attività e sistema">
          <h2>Attività</h2>
          <div className="scroll">
            <Activity tools={hud.tools} waiting={request?.call_id} />
          </div>
          <System stats={hud.stats} latency={hud.latency} />
        </aside>
      )}
    </div>
  )
}
