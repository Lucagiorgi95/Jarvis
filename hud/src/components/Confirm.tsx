import { useEffect, useRef, useState } from 'react'
import type { Confirmation } from '../core/protocol'

interface Props {
  request: Confirmation
  rejected: string | null
  onAnswer: (approved: boolean, pin: string) => void
}

/** Richiesta L2/L3: mostra esattamente l'azione. Il tempo scaduto equivale a un no. */
export function Confirm({ request, rejected, onAnswer }: Props) {
  const [pin, setPin] = useState('')
  const refuse = useRef<HTMLButtonElement>(null)
  const [elapsed] = useState(() => Math.max(0, (Date.now() - Date.parse(request.ts)) / 1000))
  const critical = request.level >= 3

  // il fuoco va sul rifiuto: un Invio premuto per caso non approva nulla
  useEffect(() => {
    refuse.current?.focus()
  }, [])

  const question = request.summary.replace(/\s*Risponda sì.*$/u, '')
  return (
    <div className="confirm" role="alertdialog" aria-labelledby="confirm-title" aria-describedby="confirm-what">
      <h2 id="confirm-title">{critical ? 'Azione critica' : 'Serve la Sua conferma'}</h2>
      <p id="confirm-what">{question}</p>
      {critical && (
        <label>
          PIN
          <input
            type="password"
            inputMode="numeric"
            autoComplete="off"
            value={pin}
            onChange={(event) => {
              setPin(event.target.value)
            }}
          />
        </label>
      )}
      {rejected && <p className="warning">{rejected}</p>}
      <div className="actions">
        <button
          ref={refuse}
          type="button"
          onClick={() => {
            onAnswer(false, '')
          }}
        >
          No, annulla
        </button>
        <button
          type="button"
          className="approve"
          disabled={critical && !pin}
          onClick={() => {
            onAnswer(true, pin)
          }}
        >
          Sì, procedi
        </button>
      </div>
      <div
        className="countdown"
        style={{ animationDuration: `${request.timeout_s}s`, animationDelay: `${-elapsed}s` }}
      />
    </div>
  )
}
