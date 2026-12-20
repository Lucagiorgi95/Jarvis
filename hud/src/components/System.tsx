import { seconds } from '../core/labels'
import type { Latency, Stats } from '../core/protocol'

export function System({ stats, latency }: { stats: Stats | null; latency: Latency }) {
  return (
    <section className="panel system" aria-label="Sistema">
      <h2>Sistema</h2>
      {stats ? <Details stats={stats} latency={latency} /> : <p className="muted">In attesa dei dati…</p>}
    </section>
  )
}

function Details({ stats, latency }: { stats: Stats; latency: Latency }) {
  const others = stats.model.others
  return (
    <>
      <Meter label="CPU" value={stats.cpu / 100} text={`${Math.round(stats.cpu)}%`} />
      <Meter
        label="Memoria"
        value={stats.ram_used_gb / stats.ram_total_gb}
        text={`${gb(stats.ram_used_gb)} di ${gb(Math.round(stats.ram_total_gb))} GB`}
      />
      <Meter
        label="Disco"
        value={1 - stats.disk_free_gb / stats.disk_total_gb}
        text={`${gb(stats.disk_free_gb)} GB liberi`}
      />
      <dl>
        <dt>Modello</dt>
        <dd>{modelText(stats)}</dd>
        <dt>Ultima risposta</dt>
        <dd>{latencyText(latency)}</dd>
      </dl>
      {others.length > 0 && (
        <p className="warning">
          Anche {others.join(', ')} occupa la memoria della GPU: Jarvis può rallentare.
        </p>
      )}
    </>
  )
}

function Meter({ label, value, text }: { label: string; value: number; text: string }) {
  const percent = Math.round(Math.min(1, Math.max(0, value)) * 100)
  return (
    <div className={`meter ${percent >= 90 ? 'high' : ''}`}>
      <div className="row">
        <span>{label}</span>
        <span>{text}</span>
      </div>
      <div
        className="track"
        role="meter"
        aria-label={label}
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div style={{ transform: `scaleX(${percent / 100})` }} />
      </div>
    </div>
  )
}

const gb = (value: number) => value.toLocaleString('it-IT')

function modelText({ model }: Stats): string {
  if (model.loaded === null) return 'Server non raggiungibile'
  if (!model.loaded) return 'Non ancora caricato'
  return model.vram_gb === null ? 'Pronto' : `Pronto, ${gb(model.vram_gb)} GB di VRAM`
}

function latencyText({ text_ms, audio_ms }: Latency): string {
  if (audio_ms !== undefined) return `Voce dopo ${seconds(audio_ms)}`
  return text_ms === undefined ? '–' : `Testo dopo ${seconds(text_ms)}`
}
