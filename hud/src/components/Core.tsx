import { useEffect, useRef } from 'react'
import { ease, LOOKS, radius, sphere, type LookName, type Rgb } from '../core/field'
import type { Level } from '../core/useJarvis'

const POINTS = sphere(1300)
const COUNT = POINTS.length / 3
const LEVEL_TTL_MS = 250 // senza nuovi livelli l'audio è finito
const IDLE_FRAME_MS = 40 // a riposo 25 fps: la CPU serve alla voce
const TILT = 0.36

interface Props {
  look: LookName
  level: React.RefObject<Level>
}

export function Core({ look, level }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const target = useRef(look)
  useEffect(() => {
    target.current = look
  }, [look])

  useEffect(() => {
    const element = canvas.current
    const ctx = element?.getContext('2d')
    if (!element || !ctx) return
    const still = window.matchMedia('(prefers-reduced-motion: reduce)')
    const now = { ...LOOKS.offline }
    let push = 0
    let angle = 0
    let phase = 0
    let last = performance.now()
    let frame = 0

    const draw = (time: number) => {
      frame = requestAnimationFrame(draw)
      const calm = ['idle', 'private', 'offline'].includes(target.current) || still.matches
      if (time - last < (calm ? IDLE_FRAME_MS : 0)) return
      const dt = Math.min((time - last) / 1000, 0.1)
      last = time

      const goal = LOOKS[target.current]
      for (const key of ['spin', 'swell', 'pace', 'audio'] as const) {
        now[key] = ease(now[key], goal[key], dt, 4)
      }
      now.color = now.color.map((c, i) => ease(c, goal.color[i] ?? c, dt, 5)) as Rgb
      const heard = time - level.current.at < LEVEL_TTL_MS ? level.current.value : 0
      push = ease(push, heard * now.audio, dt, heard > push ? 22 : 9)
      if (!still.matches) {
        angle += (now.spin / 60) * Math.PI * 2 * dt
        phase += now.pace * dt
      }

      const ratio = Math.min(window.devicePixelRatio, 2)
      const size = element.clientWidth
      const pixels = Math.round(size * ratio)
      if (element.width !== pixels) element.width = element.height = pixels
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
      ctx.clearRect(0, 0, size, size)
      paint(ctx, size, now, { angle, phase, push })
    }
    frame = requestAnimationFrame(draw)
    return () => {
      cancelAnimationFrame(frame)
    }
  }, [level])

  return <canvas ref={canvas} className="core-canvas" aria-hidden="true" />
}

function paint(
  ctx: CanvasRenderingContext2D,
  size: number,
  look: { color: Rgb; swell: number },
  motion: { angle: number; phase: number; push: number },
): void {
  const half = size / 2
  const scale = size * 0.34
  const rgb = look.color.map(Math.round).join(' ')
  const glow = ctx.createRadialGradient(half, half, 0, half, half, scale * 1.5)
  glow.addColorStop(0, `rgb(${rgb} / ${0.13 + motion.push * 0.4})`)
  glow.addColorStop(1, `rgb(${rgb} / 0)`)
  ctx.fillStyle = glow
  ctx.fillRect(0, 0, size, size)

  const [cos, sin] = [Math.cos(motion.angle), Math.sin(motion.angle)]
  for (let i = 0; i < COUNT; i++) {
    const x = POINTS[i * 3] ?? 0
    const y = POINTS[i * 3 + 1] ?? 0
    const z = POINTS[i * 3 + 2] ?? 0
    const r = radius(y, Math.atan2(z, x), motion.phase, look.swell, motion.push)
    const px = (x * cos - z * sin) * r
    const side = (x * sin + z * cos) * r
    const py = y * r * Math.cos(TILT) - side * Math.sin(TILT)
    // 0 = dietro, 1 = davanti
    const depth = Math.max(0, (y * r * Math.sin(TILT) + side * Math.cos(TILT) + 1.3) / 2.6)
    const crest = Math.max(0, r - 1) * 4
    const zoom = scale * (0.82 + depth * 0.26)
    ctx.fillStyle = `rgb(${rgb} / ${Math.min(1, 0.06 + depth * depth * 0.7 + crest)})`
    ctx.beginPath()
    ctx.arc(half + px * zoom, half + py * zoom, 0.4 + depth * 1.2 + crest * 1.6, 0, 7)
    ctx.fill()
  }
}
