import { useEffect, useRef } from 'react'
import { clock } from '../core/labels'
import type { Entry } from '../core/protocol'

const WHO: Record<Entry['role'], string> = {
  user: 'Lei',
  assistant: 'Jarvis',
  notice: 'Avviso',
  error: 'Problema',
}

/** Cronologia completa, nel pannello di sinistra. */
export function Conversation({ entries }: { entries: Entry[] }) {
  const list = useRef<HTMLDivElement>(null)
  const follow = useRef(true) // chi sta rileggendo più su non viene riportato in fondo

  useEffect(() => {
    const box = list.current
    if (box && follow.current) box.scrollTop = box.scrollHeight
  }, [entries])

  const onScroll = () => {
    const box = list.current
    if (box) follow.current = box.scrollHeight - box.scrollTop - box.clientHeight < 60
  }

  return (
    <div className="scroll" ref={list} onScroll={onScroll}>
      {entries.length === 0 && <p className="muted">Qui resta quello che vi siete detti</p>}
      {entries.map((entry) => (
        <article key={entry.id} className={`entry ${entry.role}`}>
          <header className="row">
            {WHO[entry.role]} <time dateTime={entry.ts}>{clock(entry.ts)}</time>
          </header>
          <p>{entry.text}</p>
        </article>
      ))}
    </div>
  )
}
