import type { Command, ServerMessage } from './protocol'

const FIRST_RETRY_MS = 500
const MAX_RETRY_MS = 8000

export interface Handlers {
  message: (message: ServerMessage) => void
  offline: () => void
}

/** WebSocket con riconnessione automatica (attesa raddoppiata, massimo 8 s). */
export class Connection {
  private socket: WebSocket | null = null
  private timer: number | undefined
  private retry = FIRST_RETRY_MS
  private closed = false

  constructor(
    private readonly url: string,
    private readonly handlers: Handlers,
  ) {
    this.open()
  }

  private open(): void {
    const socket = new WebSocket(this.url)
    this.socket = socket
    socket.onmessage = (event: MessageEvent<string>) => {
      this.retry = FIRST_RETRY_MS
      this.handlers.message(JSON.parse(event.data) as ServerMessage)
    }
    socket.onclose = () => {
      if (this.closed) return
      this.handlers.offline()
      this.timer = window.setTimeout(() => {
        this.open()
      }, this.retry)
      this.retry = Math.min(this.retry * 2, MAX_RETRY_MS)
    }
  }

  /** false = non collegato: il comando non è partito. */
  send(command: Command): boolean {
    if (this.socket?.readyState !== WebSocket.OPEN) return false
    this.socket.send(JSON.stringify(command))
    return true
  }

  close(): void {
    this.closed = true
    window.clearTimeout(this.timer)
    this.socket?.close()
  }
}

export function socketUrl(location: Location): string {
  return `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`
}
