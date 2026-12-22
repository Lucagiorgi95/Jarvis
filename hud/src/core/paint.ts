// Disegno del nucleo: sfera di punti illuminata di lato e anello graduato.
import { radius, sphere, type Rgb } from './field'

const POINTS = sphere(2600)
const COUNT = POINTS.length / 3
const LON = Float32Array.from({ length: COUNT }, (_, i) => Math.atan2(POINTS[i * 3 + 2] ?? 0, POINTS[i * 3] ?? 0))
const TILT = 0.36
const [COS_T, SIN_T] = [Math.cos(TILT), Math.sin(TILT)]
const LIGHT = [-0.48, -0.6, 0.64] as const // da sinistra in alto, verso chi guarda
const SHADES = 12 // un solo riempimento per tonalità: 12 per fotogramma invece di 2600
const WHITE: Rgb = [255, 255, 255]
const AMBER: Rgb = [242, 179, 93]

export const TICKS = 120
export const TRAIL = TICKS / 2 + 1 // livelli recenti: scendono dai due lati dell'anello

export interface Scene {
  color: Rgb
  swell: number
  work: number // 0–1: un arco gira sull'anello
  angle: number
  phase: number
  push: number
  trail: number[]
  remaining: number | null // 0–1: tempo per confermare
}

const buckets: number[][] = Array.from({ length: SHADES }, () => [])

export function paint(ctx: CanvasRenderingContext2D, w: number, h: number, s: Scene): void {
  const half = Math.min(w, h) / 2
  ctx.clearRect(0, 0, w, h)
  ctx.save()
  ctx.translate(w / 2, h / 2)
  paintSphere(ctx, half * 0.66, s)
  paintRing(ctx, half * 0.88, half * 0.1, s)
  ctx.restore()
}

function paintSphere(ctx: CanvasRenderingContext2D, scale: number, s: Scene): void {
  const [cos, sin] = [Math.cos(s.angle), Math.sin(s.angle)]
  for (const bucket of buckets) bucket.length = 0
  for (let i = 0; i < COUNT; i++) {
    const x = POINTS[i * 3] ?? 0
    const y = POINTS[i * 3 + 1] ?? 0
    const z = POINTS[i * 3 + 2] ?? 0
    const r = radius(y, LON[i] ?? 0, s.phase, s.swell, s.push)
    const px = x * cos - z * sin
    const side = x * sin + z * cos
    const py = y * COS_T - side * SIN_T
    const pz = y * SIN_T + side * COS_T // > 0 = davanti
    const lit = Math.max(0, px * LIGHT[0] + py * LIGHT[1] + pz * LIGHT[2])
    const shade = pz < 0 ? 0.12 : 0.24 + 0.78 * lit ** 1.3 + Math.max(0, r - 1) * 0.5
    const zoom = scale * r * (0.94 + pz * 0.08)
    buckets[Math.min(SHADES - 1, Math.floor(shade * SHADES))]?.push(px * zoom, py * zoom)
  }
  buckets.forEach((bucket, i) => {
    const b = (i + 0.5) / SHADES
    const tone = b < 0.6 ? mix(deepen(s.color), s.color, b / 0.6) : mix(s.color, WHITE, b - 0.6)
    ctx.fillStyle = rgba(tone, 0.35 + b * 0.65)
    const dot = (scale / 230) * (0.7 + b * 1.9)
    ctx.beginPath()
    for (let j = 0; j < bucket.length; j += 2) {
      const [x, y] = [bucket[j] ?? 0, bucket[j + 1] ?? 0]
      ctx.moveTo(x + dot, y)
      ctx.arc(x, y, dot, 0, 7)
    }
    ctx.fill()
  })
}

function paintRing(ctx: CanvasRenderingContext2D, r: number, reach: number, s: Scene): void {
  const head = (s.phase * 14) % TICKS
  ctx.lineWidth = 1.5
  ctx.lineCap = 'round'
  for (let i = 0; i < TICKS; i++) {
    const sound = s.trail[Math.min(i, TICKS - i)] ?? 0
    const behind = (head - i + TICKS) % TICKS
    const comet = s.work * Math.max(0, 1 - behind / 36)
    const counting = s.remaining !== null && i < s.remaining * TICKS
    const bright = counting ? 0.95 : Math.max(sound * 1.4, comet)
    const length = reach * ((i % 10 ? 0.22 : 0.42) + sound * 0.8)
    const a = (i / TICKS) * Math.PI * 2 - Math.PI / 2
    const [c, n] = [Math.cos(a), Math.sin(a)]
    ctx.strokeStyle = rgba(counting ? AMBER : s.color, Math.min(1, 0.2 + bright * 0.8))
    ctx.beginPath()
    ctx.moveTo(c * r, n * r)
    ctx.lineTo(c * (r + length), n * (r + length))
    ctx.stroke()
  }
}

/** Stessa tinta, più scura e satura: il lato in ombra non diventa grigio. */
function deepen(color: Rgb): Rgb {
  return color.map((c) => 200 * (c / 255) ** 2.4) as Rgb
}

function mix(a: Rgb, b: Rgb, t: number): Rgb {
  return a.map((c, i) => c + ((b[i] ?? c) - c) * t) as Rgb
}

const rgba = (c: Rgb, alpha: number) => `rgb(${c.map(Math.round).join(' ')} / ${alpha})`
