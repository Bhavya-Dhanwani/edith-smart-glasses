import { useEffect, useRef, type ReactNode } from 'react'
import css from '../css/Bits.module.css'

/** Letters that stretch towards the pointer. The font has a real width axis, so they stay well drawn. */
export function Stretch({ text, className = '' }: { text: string; className?: string }) {
  const box = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce), (hover: none)').matches) return
    const letters = [...box.current!.children] as HTMLElement[]
    const now = letters.map(() => 0); let x = 0, near = 0, running = 0
    const step = () => {
      const r = box.current!.getBoundingClientRect(); let moving = false
      letters.forEach((l, i) => {
        const at = r.left + (r.width * (i + 0.5)) / letters.length
        const goal = near * Math.max(0, 1 - Math.abs(x - at) / (r.width * 0.38))
        now[i] += (goal - now[i]) * 0.14
        if (Math.abs(goal - now[i]) > 0.002) moving = true
        l.style.flexGrow = String(1 + now[i] * 1.3); l.style.fontStretch = `${100 + now[i] * 25}%`; l.style.fontWeight = String(Math.round(800 + now[i] * 100))
      })
      running = moving ? requestAnimationFrame(step) : 0
    }
    const move = (e: PointerEvent) => {
      const r = box.current!.getBoundingClientRect(); x = e.clientX
      near = e.clientY > r.top - 120 && e.clientY < r.bottom + 120 ? 1 : 0
      running ||= requestAnimationFrame(step)
    }
    addEventListener('pointermove', move, { passive: true })
    return () => { removeEventListener('pointermove', move); cancelAnimationFrame(running) }
  }, [])
  return <span ref={box} className={`big ${css.stretch} ${className}`} role="text" aria-label={text}>{[...text].map((c, i) => <span key={i} aria-hidden="true">{c === ' ' ? '\u00a0' : c}</span>)}</span>
}

/** Button face: the words roll over and ink rises behind them. */
export const Roll = ({ children }: { children: ReactNode }) => <span className={css.roll}><span>{children}</span><span aria-hidden="true">{children}</span></span>

/** A small label that trails the pointer: what a part is, or what you can do here. */
export function Pointer({ part }: { part: { name: string; note: string } | null }) {
  const tag = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = tag.current!; let x = 0, y = 0, tx = 0, ty = 0, running = 0
    const step = () => {
      x += (tx - x) * 0.22; y += (ty - y) * 0.22
      const flip = tx > innerWidth - 240
      el.style.transform = `translate(${x}px, ${y}px) translate(${flip ? 'calc(-100% - 18px)' : '18px'}, 18px)`
      running = Math.abs(tx - x) + Math.abs(ty - y) > 0.3 ? requestAnimationFrame(step) : 0
    }
    const move = (e: PointerEvent) => {
      tx = e.clientX; ty = e.clientY
      const hint = e.pointerType === 'mouse' && !(e.target as Element).closest('a, button') && (e.target as Element).closest<HTMLElement>('[data-hint]')
      el.dataset.hint = hint ? hint.dataset.hint : ''
      running ||= requestAnimationFrame(step)
    }
    addEventListener('pointermove', move, { passive: true }); addEventListener('pointerdown', move, { passive: true })
    return () => { removeEventListener('pointermove', move); removeEventListener('pointerdown', move); cancelAnimationFrame(running) }
  }, [])
  return <div ref={tag} className={css.pointer} data-part={part ? '' : undefined} aria-hidden="true">{part && <><b>{part.name}</b>{part.note}</>}</div>
}

/** Four small bars that dance while there is music. */
export const Bars = ({ on }: { on: boolean }) => <span className={css.bars} data-on={on ? '' : undefined} aria-hidden="true"><i /><i /><i /><i /></span>
