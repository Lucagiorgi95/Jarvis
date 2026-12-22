import { useEffect, useRef } from 'react'
import { outcome, status, toolLabel } from '../core/labels'
import type { Turn } from '../core/turn'

interface Props {
  turn: Turn
  partial: string
  busy: boolean
}

/** Scambio in corso, sotto il nucleo: richiesta, strumenti usati, risposta. */
export function Exchange({ turn, partial, busy }: Props) {
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (partial && box.current) box.current.scrollTop = box.current.scrollHeight
  }, [partial])

  const { question, reply, tools } = turn
  return (
    <div className="exchange" ref={box}>
      {question && <p className="question">{question.text}</p>}
      {tools.length > 0 && (
        <ul className="steps">
          {tools.map((item) => (
            <li key={item.call_id + item.ts} className={status(item)}>
              <span>{toolLabel(item.tool)}</span> {outcome(item)}
            </li>
          ))}
        </ul>
      )}
      <p className="visually-hidden" aria-live="polite">
        {reply?.text}
      </p>
      <p className={`reply ${reply?.role ?? ''}`} aria-hidden="true">
        {partial || (!busy && reply?.text)}
        {partial && <span className="caret" />}
      </p>
    </div>
  )
}
