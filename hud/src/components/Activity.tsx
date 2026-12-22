import { argsText, clock, outcome, status, toolLabel } from '../core/labels'
import type { ToolItem } from '../core/protocol'

export function Activity({ tools, waiting }: { tools: ToolItem[]; waiting?: string }) {
  if (tools.length === 0) return <p className="muted">Qui compaiono le azioni svolte</p>
  return (
    <ul className="activity">
      {[...tools].reverse().map((item) => (
        <li key={item.call_id + item.ts} className={status(item)}>
          <div className="row">
            <strong>{toolLabel(item.tool)}</strong>
            <time dateTime={item.ts}>{clock(item.ts)}</time>
          </div>
          <p className="outcome">{outcome(item, waiting)}</p>
          {item.tool !== 'calculate' && argsText(item.args) && <p className="args">{argsText(item.args)}</p>}
          {item.result?.untrusted && <p className="tag">Contenuto esterno</p>}
        </li>
      ))}
    </ul>
  )
}
