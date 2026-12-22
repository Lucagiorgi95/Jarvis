// Nucleo: sfera di punti percorsa da onde. Solo matematica, senza canvas (testabile).
import type { AssistantState } from './protocol'

export type Rgb = [number, number, number]
export type LookName = AssistantState | 'private' | 'offline'

export interface Look {
  color: Rgb
  spin: number // giri al minuto
  swell: number // ampiezza delle onde a riposo
  pace: number // velocità delle onde
  audio: number // quanto il livello audio deforma la sfera
  work: number // 1 = un arco gira sull'anello
}

const ICE: Rgb = [112, 205, 232]
const MINT: Rgb = [126, 232, 196]
const AMBER: Rgb = [242, 179, 93]

export const LOOKS: Record<LookName, Look> = {
  idle: { color: ICE, spin: 1, swell: 0.045, pace: 0.5, audio: 0, work: 0 },
  listening: { color: MINT, spin: 1.5, swell: 0.05, pace: 1, audio: 0.3, work: 0 },
  follow_up: { color: MINT, spin: 1.5, swell: 0.05, pace: 0.8, audio: 0.3, work: 0 },
  transcribing: { color: ICE, spin: 5, swell: 0.1, pace: 2, audio: 0, work: 1 },
  thinking: { color: ICE, spin: 7, swell: 0.16, pace: 2.6, audio: 0, work: 1 },
  acting: { color: AMBER, spin: 9, swell: 0.13, pace: 3.2, audio: 0, work: 1 },
  awaiting_confirmation: { color: AMBER, spin: 1, swell: 0.05, pace: 1.6, audio: 0.3, work: 0 },
  speaking: { color: ICE, spin: 2.5, swell: 0.07, pace: 1.6, audio: 0.36, work: 0 },
  private: { color: [120, 138, 150], spin: 0.3, swell: 0.008, pace: 0.2, audio: 0, work: 0 },
  offline: { color: [90, 104, 114], spin: 0, swell: 0, pace: 0, audio: 0, work: 0 },
}

/** Punti equidistanti sulla sfera unitaria (spirale di Fibonacci). */
export function sphere(count: number): Float32Array {
  const points = new Float32Array(count * 3)
  const golden = Math.PI * (3 - Math.sqrt(5))
  for (let i = 0; i < count; i++) {
    const y = 1 - (2 * (i + 0.5)) / count
    const r = Math.sqrt(1 - y * y)
    points[i * 3] = Math.cos(golden * i) * r
    points[i * 3 + 1] = y
    points[i * 3 + 2] = Math.sin(golden * i) * r
  }
  return points
}

/** Raggio di un punto (1 = sfera ferma): due onde incrociate più la spinta dell'audio. */
export function radius(y: number, lon: number, phase: number, swell: number, push: number): number {
  const wave = Math.sin(y * 5 + phase) + Math.sin(lon * 3 - phase * 0.7)
  const ripple = Math.sin(y * 11 - phase * 2.2) * Math.cos(lon * 4 + phase)
  return 1 + swell * 0.5 * wave + push * (0.35 + 0.65 * ripple)
}

/** Avvicina `from` a `to` in modo indipendente dalla frequenza dei fotogrammi. */
export function ease(from: number, to: number, dt: number, rate: number): number {
  return to + (from - to) * Math.exp(-rate * dt)
}
