import { useEffect, useRef } from 'react'
import { ease, LOOKS, type LookName, type Rgb } from '../core/field'
import { paint, TRAIL } from '../core/paint'
import type { Confirmation } from '../core/protocol'
import type { Level } from '../core/useJarvis'

const LEVEL_TTL_MS = 250 // senza nuovi livelli l'audio è finito
// la CPU serve alla voce: ~30 fps in azione, 20 a riposo
const FRAME_MS = 30
const IDLE_FRAME_MS = 45
const TRAIL_STEP_MS = 30

interface Props {
  look: LookName
  level: React.RefObject<Level>
  request: Confirmation | null
}

export function Core({ look, level, request }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const target = useRef({ look, request })
  useEffect(() => {
    target.current = { look, request }
  }, [look, request])

  useEffect(() => {
    const element = canvas.current
    const ctx = element?.getContext('2d')
    if (!element || !ctx) return
    const still = window.matchMedia('(prefers-reduced-motion: reduce)')
    const now = { ...LOOKS.offline }
    const trail = new Array<number>(TRAIL).fill(0)
    let push = 0
    let angle = 0
    let phase = 0
    let last = performance.now()
    let stepped = last
    let frame = 0

    const draw = (time: number) => {
      frame = requestAnimationFrame(draw)
      const { look, request } = target.current
      const calm = ['idle', 'private', 'offline'].includes(look) || still.matches
      if (time - last < (calm ? IDLE_FRAME_MS : FRAME_MS)) return
      const dt = Math.min((time - last) / 1000, 0.1)
      last = time

      const goal = LOOKS[look]
      for (const key of ['spin', 'swell', 'pace', 'audio', 'work'] as const) {
        now[key] = ease(now[key], goal[key], dt, 4)
      }
      now.color = now.color.map((c, i) => ease(c, goal.color[i] ?? c, dt, 5)) as Rgb
      const heard = time - level.current.at < LEVEL_TTL_MS && goal.audio > 0 ? level.current.value : 0
      push = ease(push, heard * now.audio, dt, heard * now.audio > push ? 22 : 9)
      if (still.matches) {
        trail.fill(heard)
      } else {
        angle += (now.spin / 60) * Math.PI * 2 * dt
        phase += now.pace * dt
        for (stepped = Math.max(stepped, time - 200); time - stepped >= TRAIL_STEP_MS; stepped += TRAIL_STEP_MS) {
          trail.pop()
          trail.unshift(heard)
        }
      }

      const ratio = Math.min(window.devicePixelRatio, 2)
      const [w, h] = [element.clientWidth, element.clientHeight]
      const [pw, ph] = [Math.round(w * ratio), Math.round(h * ratio)]
      if (element.width !== pw || element.height !== ph) [element.width, element.height] = [pw, ph]
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
      const remaining = request && left(request)
      paint(ctx, w, h, { ...now, angle, phase, push, trail, remaining })
    }
    frame = requestAnimationFrame(draw)
    return () => {
      cancelAnimationFrame(frame)
    }
  }, [level])

  return <canvas ref={canvas} className="core" aria-hidden="true" />
}

function left({ ts, timeout_s }: Confirmation): number {
  const elapsed = (Date.now() - Date.parse(ts)) / 1000
  return Math.min(1, Math.max(0, 1 - elapsed / timeout_s))
}
