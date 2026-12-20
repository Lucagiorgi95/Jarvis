import { useEffect, useRef } from 'react'
import { clock } from '../core/labels'
import type { Entry } from '../core/protocol'

const EXAMPLES = [
  'Imposta un timer di 10 minuti per la pasta',
  'Ricordami di chiamare Marco alle 18',
  'Quanto fa il 18 per cento di 250?',
  'Quanta memoria sto usando?',
]

const WHO: Record<Entry['role'], string> = {
  user: 'Lei',
  assistant: 'Jarvis',
  notice: 'Avviso',
  error: 'Problema',
}

interface Props {
  entries: Entry[]
  partial: string
  busy: boolean
  ready: boolean
  onExample: (text: string) => void
}

export function Conversation({ entries, partial, busy, ready, onExample }: Props) {
  const list = useRef<HTMLDivElement>(null)
  const follow = useRef(true) // chi sta rileggendo più su non viene riportato in fondo

  useEffect(() => {
    const box = list.current
    if (box && follow.current) box.scrollTop = box.scrollHeight
  }, [entries, partial, busy])

  useEffect(() => {
    const box = list.current
    if (!box) return
    const observer = new ResizeObserver(() => {
      if (follow.current) box.scrollTop = box.scrollHeight
    })
    observer.observe(box)
    return () => {
      observer.disconnect()
    }
  }, [])

  const onScroll = () => {
    const box = list.current
    if (box) follow.current = box.scrollHeight - box.scrollTop - box.clientHeight < 60
  }

  return (
    <section className="conversation" aria-label="Conversazione">
      <div className="scroll" ref={list} onScroll={onScroll} role="log" aria-live="polite">
        {entries.length === 0 && !partial && (
          <div className="empty">
            <p>Può chiedermi, per esempio:</p>
            {EXAMPLES.map((text) => (
              <button
                key={text}
                type="button"
                className="example"
                disabled={!ready}
                onClick={() => {
                  onExample(text)
                }}
              >
                {text}
              </button>
            ))}
          </div>
        )}
        {entries.map((entry) => (
          <article key={entry.id} className={`entry ${entry.role}`}>
            <header>
              {WHO[entry.role]} <time dateTime={entry.ts}>{clock(entry.ts)}</time>
            </header>
            <p>{entry.text}</p>
          </article>
        ))}
        {(partial || busy) && (
          <article className="entry assistant" aria-hidden="true">
            <header>{WHO.assistant}</header>
            <p>
              {partial}
              <span className="caret" />
            </p>
          </article>
        )}
      </div>
    </section>
  )
}
