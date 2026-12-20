import { useEffect, useRef, useState } from 'react'
import { MicIcon, SendIcon, StopIcon } from './icons'

interface Props {
  disabled: boolean
  busy: boolean
  canListen: boolean
  listening: boolean
  placeholder: string
  onSend: (text: string) => boolean
  onListen: () => void
  onStop: () => void
}

export function Composer(props: Props) {
  const { disabled, busy, canListen, listening, placeholder, onSend, onListen, onStop } = props
  const [text, setText] = useState('')
  const input = useRef<HTMLInputElement>(null)

  // Esc ferma tutto; Spazio (fuori da campi e pulsanti) ascolta; "/" scrive
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const free = !(event.target instanceof Element && event.target.closest('input, button'))
      if (event.key === 'Escape') onStop()
      else if (free && event.code === 'Space' && canListen && !event.repeat) onListen()
      else if (free && event.key === '/') input.current?.focus()
      else return
      event.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
    }
  }, [canListen, onListen, onStop])

  const submit = (event: React.SyntheticEvent) => {
    event.preventDefault()
    if (text.trim() && onSend(text.trim())) setText('')
  }

  return (
    <form className="composer" onSubmit={submit}>
      {canListen && (
        <button
          type="button"
          className={`round ${listening ? 'live' : ''}`}
          onClick={onListen}
          disabled={disabled || listening}
          aria-label="Parla adesso"
          title="Parla adesso (barra spaziatrice)"
        >
          <MicIcon />
        </button>
      )}
      <input
        ref={input}
        value={text}
        onChange={(event) => {
          setText(event.target.value)
        }}
        placeholder={placeholder}
        disabled={disabled}
        maxLength={4000}
        aria-label="Messaggio per Jarvis"
        autoComplete="off"
      />
      {busy ? (
        <button type="button" className="round stop" onClick={onStop} aria-label="Ferma" title="Ferma (Esc)">
          <StopIcon />
        </button>
      ) : (
        <button type="submit" className="round" disabled={disabled || !text.trim()} aria-label="Invia">
          <SendIcon />
        </button>
      )}
    </form>
  )
}
