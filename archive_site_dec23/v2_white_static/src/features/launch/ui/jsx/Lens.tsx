import lens from '../../../../assets/lens.webp'
import lensTall from '../../../../assets/lens-tall.webp'
import { QUESTIONS, STEPS, useAsk } from '../../hooks/useAsk'
import css from '../css/Lens.module.css'

/** What the wearer sees. Ask something and the answer takes as long as the real glasses are expected to. */
export function Lens() {
  const { question, step, ask } = useAsk()
  const answered = step === STEPS.length
  const { ask: asked, answer, more } = QUESTIONS[question]

  return (
    <section id="try" className={css.lens}>
      <div className={css.view}><div>
        <picture>
          <source media="(max-width: 640px)" srcSet={lensTall} width={576} height={1024} />
          <img src={lens} width={1280} height={720} loading="lazy" alt="Looking through the glasses at the Moon above city lights" />
        </picture>
        <div className={css.hud} aria-live="polite">
          <p>{asked}</p>
          {answered ? <><strong>{answer}</strong><p>{more}</p></> : <p className={css.wait}>{STEPS[step].detail}…</p>}
        </div>
      </div></div>
      <div className={css.panel}>
        <div>
          <h2>Ask it something</h2>
          <p>This is the view through the left lens. Pick a question and wait as long as you would with the glasses on.</p>
        </div>
        <div>
          <div className={css.questions}>
            {QUESTIONS.map((q, i) => <button key={q.ask} aria-pressed={i === question} onClick={() => ask(i)}>{q.ask}</button>)}
          </div>
          <ol className={css.steps} aria-hidden="true">
            {STEPS.map((s, i) => (
              <li key={s.name} style={{ flexGrow: s.ms }} data-state={step > i ? 'done' : step === i ? 'now' : undefined}>
                <i key={question} style={{ animationDuration: `${s.ms}ms` }} />{s.name}
              </li>
            ))}
          </ol>
          <p className={css.note}>A simulation. 3 seconds is my estimate on a 4G hotspot.</p>
        </div>
      </div>
    </section>
  )
}
