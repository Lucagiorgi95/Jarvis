import { useCallback, useEffect, useReducer, useRef } from 'react'
import { Connection, socketUrl } from './connection'
import type { Command } from './protocol'
import { initial, reduce, type HudState } from './store'

export interface Level {
  value: number
  at: number
}

/** Stato dell'assistente, livello audio (fuori da React) e invio dei comandi. */
export function useJarvis(): {
  hud: HudState
  level: React.RefObject<Level>
  send: (command: Command) => boolean
  dismiss: () => void
} {
  const [hud, dispatch] = useReducer(reduce, initial)
  const level = useRef<Level>({ value: 0, at: 0 })
  const connection = useRef<Connection | null>(null)

  useEffect(() => {
    const link = new Connection(socketUrl(window.location), {
      message: (m) => {
        if (m.type === 'event' && m.event === 'AudioLevel') {
          level.current = { value: m.data.level, at: performance.now() }
        } else {
          dispatch(m)
        }
      },
      offline: () => {
        dispatch({ type: 'offline' })
      },
    })
    connection.current = link
    return () => {
      link.close()
    }
  }, [])

  const send = useCallback((command: Command) => connection.current?.send(command) ?? false, [])
  const dismiss = useCallback(() => {
    dispatch({ type: 'dismiss' })
  }, [])
  return { hud, level, send, dismiss }
}
