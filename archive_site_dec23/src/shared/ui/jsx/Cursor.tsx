import gsap from 'gsap'
import { useEffect, useRef, useState } from 'react'
import css from '../css/Cursor.module.css'

/** A label that trails the mouse over anything marked data-cursor="…". The real cursor stays. */
export function Cursor() {
  const ref = useRef<HTMLDivElement>(null)
  const [label, setLabel] = useState('')
  const [on, setOn] = useState(false)
  useEffect(() => {
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return
    const x = gsap.quickTo(ref.current, 'x', { duration: 0.5, ease: 'power3' })
    const y = gsap.quickTo(ref.current, 'y', { duration: 0.5, ease: 'power3' })
    const move = (e: PointerEvent) => {
      x(e.clientX); y(e.clientY)
      const text = (e.target as Element).closest?.<HTMLElement>('[data-cursor]')?.dataset.cursor
      setOn(Boolean(text) && !e.buttons)
      if (text) setLabel(text)
    }
    window.addEventListener('pointermove', move, { passive: true })
    return () => window.removeEventListener('pointermove', move)
  }, [])
  return <div ref={ref} className={css.cursor} data-on={on} aria-hidden="true"><span>{label}</span></div>
}
