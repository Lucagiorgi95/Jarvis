import { useCallback } from 'react'
import { Activity } from './components/Activity'
import { Composer } from './components/Composer'
import { Confirm } from './components/Confirm'
import { Conversation } from './components/Conversation'
import { Core } from './components/Core'
import { MicIcon, MicOffIcon } from './components/icons'
import { System } from './components/System'
import type { LookName } from './core/field'
import { STATE_LABEL } from './core/labels'
import type { HudState } from './core/store'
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
  if (!hud.online) return 'Jarvis è spento o si sta riavviando: mi ricollego da solo.'
  if (hud.loading) return hud.loading
  if (hud.private) return 'Il microfono è spento. Può comunque scrivere.'
  if (hud.state === 'listening') return 'Parli pure. Esc per annullare.'
  if (hud.state !== 'idle') return ''
  return hud.meta?.voice ? 'Dica "Hey Jarvis" o prema la barra spaziatrice.' : 'Scriva qui sotto.'
}

export function App() {
  const { hud, level, send, dismiss } = useJarvis()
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

  return (
    <div className="app">
      <header className="bar">
        <h1>{hud.meta?.name ?? 'Jarvis'}</h1>
        {voice && hud.online && (
          <button
            type="button"
            className={`privacy ${hud.private ? 'on' : ''}`}
            aria-pressed={hud.private}
            disabled={!ready}
            onClick={() => {
              send({ type: 'privacy', on: !hud.private })
            }}
          >
            {hud.private ? <MicOffIcon /> : <MicIcon />}
            {hud.private ? 'Microfono spento' : 'Microfono acceso'}
          </button>
        )}
      </header>

      <Conversation
        entries={hud.entries}
        partial={hud.partial}
        busy={hud.state === 'thinking' || hud.state === 'acting'}
        ready={ready}
        onExample={say}
      />

      <main className="stage">
        <Core look={look} level={level} />
        <div className="status" role="status">
          <p className={`state ${look}`}>{headline(hud, look)}</p>
          <p className="hint">{hint(hud)}</p>
        </div>
        {request && (
          <Confirm
            key={request.call_id}
            request={request}
            rejected={hud.rejected}
            onAnswer={(approved, pin) => {
              dismiss()
              send({ type: 'confirm', call_id: request.call_id, approved, pin })
            }}
          />
        )}
      </main>

      <aside className="side">
        <Activity tools={hud.tools} confirmation={request} />
        <System stats={hud.stats} latency={hud.latency} />
      </aside>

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
          placeholder={ready ? 'Scriva a Jarvis…' : 'Un momento…'}
          onSend={say}
          onListen={listen}
          onStop={stop}
        />
      </footer>
    </div>
  )
}
