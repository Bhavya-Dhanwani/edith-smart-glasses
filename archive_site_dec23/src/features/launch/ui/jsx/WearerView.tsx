import { STEPS, useAsk } from '../../hooks/useAsk'
import { useTyped } from '../../hooks/useTyped'
import css from '../css/WearerView.module.css'

const ANSWER = 'About 384,400 km. Light makes the trip in 1.3 seconds.'

/** What the wearer sees: an empty world, a small display, and a button to talk to it. */
export function WearerView({ active }: { active: boolean }) {
  const { holding, step, bind } = useAsk()
  const answered = step >= STEPS.length
  const answer = useTyped(ANSWER, answered)
  const status = holding ? 'Listening' : step < 0 ? 'Ready' : answered ? answer : STEPS[step].detail

  return (
    <div className={css.view} inert={!active} data-active={active}>
      <p className={css.hud} data-holding={holding}>
        {status}<i aria-hidden="true" />
      </p>
      <span className="srOnly" role="status">{answered ? ANSWER : ''}</span>
      <div className={css.ask}>
        <p>Hey EDITH, how far is the Moon?</p>
        <button className={css.hold} data-holding={holding} {...bind}>
          <span>{holding ? <b className={css.wave} aria-label="Let go"><i /><i /><i /><i /><i /></b> : answered ? 'Ask again' : 'Hold to ask'}</span>
        </button>
        <ol className={css.steps}>
          {STEPS.map((s, i) => (
            <li key={s.name} style={{ flexGrow: s.ms }} data-state={step > i ? 'done' : step === i ? 'now' : 'idle'}>
              <i style={{ transitionDuration: step === i ? `${s.ms}ms` : '0ms' }} />
              <span>{s.name}</span>
            </li>
          ))}
        </ol>
        <small>Simulated. About 3 seconds is the estimate on a 4G hotspot.</small>
      </div>
    </div>
  )
}
