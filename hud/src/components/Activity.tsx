import { argsText, clock, toolLabel } from '../core/labels'
import type { Confirmation, ToolItem } from '../core/protocol'

interface Props {
  tools: ToolItem[]
  confirmation: Confirmation | null
}

export function Activity({ tools, confirmation }: Props) {
  return (
    <section className="panel activity" aria-label="Attività">
      <h2>Attività</h2>
      {tools.length === 0 && <p className="muted">Qui compaiono le azioni svolte.</p>}
      <ul>
        {[...tools].reverse().map((item) => (
          <li key={item.call_id + item.ts} className={status(item)}>
            <div className="row">
              <strong>{toolLabel(item.tool)}</strong>
              <time dateTime={item.ts}>{clock(item.ts)}</time>
            </div>
            {argsText(item.args) && <p className="args">{argsText(item.args)}</p>}
            <p className="outcome">{outcome(item, confirmation?.call_id)}</p>
            {item.result?.untrusted && <p className="tag">Contenuto esterno</p>}
          </li>
        ))}
      </ul>
    </section>
  )
}

function status(item: ToolItem): string {
  if (!item.result) return 'running'
  return item.result.ok ? 'ok' : 'failed'
}

function outcome(item: ToolItem, waiting?: string): string {
  if (!item.result) return item.call_id === waiting ? 'Attende la Sua conferma' : 'In corso…'
  if (item.result.ok) return item.result.content || 'Fatto'
  return `Non eseguito: ${item.result.error ?? 'errore'}`
}
