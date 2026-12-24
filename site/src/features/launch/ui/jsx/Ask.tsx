import { useEffect, useRef } from 'react'
import rim from '../../../../assets/rim.webp'
import sky from '../../../../assets/sky.webp'
import { QUESTIONS, STEPS, useAsk } from '../../hooks/useAsk'
import css from '../css/Ask.module.css'
import bits from '../css/Bits.module.css'
import { Roll } from './Bits'

/** What the wearer sees. Moving the pointer turns your head: the sky moves, the glasses and the text stay with you. */
export function Ask() {
  const { question, step, ask } = useAsk()
  const box = useRef<HTMLElement>(null)
  const { ask: asked, answer, more } = QUESTIONS[question]
  const done = step === STEPS.length

  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const el = box.current!; let x = 0, y = 0, tx = 0, ty = 0, running = 0
    const step = () => {
      x += (tx - x) * 0.07; y += (ty - y) * 0.07
      el.style.setProperty('--x', x.toFixed(4)); el.style.setProperty('--y', y.toFixed(4))
      running = Math.abs(tx - x) + Math.abs(ty - y) > 0.001 ? requestAnimationFrame(step) : 0
    }
    const move = (e: PointerEvent) => { tx = (e.clientX / innerWidth) * 2 - 1; ty = (e.clientY / innerHeight) * 2 - 1; running ||= requestAnimationFrame(step) }
    el.addEventListener('pointermove', move, { passive: true })
    return () => { el.removeEventListener('pointermove', move); cancelAnimationFrame(running) }
  }, [])

  return (
    <section id="try" ref={box} className={css.ask} data-solid data-hint="Look around">
      <img className={css.sky} src={sky} alt="The Moon above city lights at night" />
      <img className={css.rim} src={rim} alt="" />
      <h2 className={css.title}>Ask it</h2>
      <div className={css.hud} aria-live="polite">
        <p>{asked}</p>
        {done ? <strong key={question}>{[...answer].map((c, i) => <span key={i} style={{ animationDelay: `${i * 28}ms` }}>{c}</span>)}</strong> : <i style={{ scale: `${(step + 1) / STEPS.length} 1` }} />}
        <p>{done ? more : STEPS[step].detail}</p>
      </div>
      <div className={css.questions}>
        {QUESTIONS.map((q, i) => <button key={q.ask} className={bits.button} aria-pressed={i === question} onClick={() => ask(i)}><Roll>{q.ask}</Roll></button>)}
      </div>
    </section>
  )
}
