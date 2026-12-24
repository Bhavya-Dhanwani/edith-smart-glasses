import { useState } from 'react'
import css from '../css/Strips.module.css'

const FIGURES = [['187 g', 'on your face'], ['12 mm', 'thick arms'], ['3 s', 'to an answer'], ['1.5 h', 'with the camera on'], ['₹8,500', 'budget']]

/** One figure per row, edge to edge. The row under the pointer turns white. */
export function Numbers() {
  return (
    <section className={css.numbers} data-solid aria-label="The numbers">
      <dl>{FIGURES.map(([n, what]) => <div key={what}><dt>{what}</dt><dd className="big">{n}</dd></div>)}</dl>
      <p>Worked out from the design, not measured yet.</p>
    </section>
  )
}

const STAGES = [
  ['Parts', 'Almost everything has arrived.', 'Done'], ['Display', 'Checking focus, and daylight.', 'Next'], ['Bench test', 'Mics, speakers, screens, camera.', 'Next'],
  ['Firmware', 'Wake word, answers, photos.', 'Next'], ['Print', 'After measuring the real parts.', 'Later'], ['Wear it', 'And measure it for real.', 'Later'],
]

/** Six strips. The one you touch opens. */
export function Progress() {
  const [open, setOpen] = useState(1)
  return (
    <section id="progress" className={css.progress} data-solid>
      <h2>Not built yet.<br />Here’s what’s next.</h2>
      <ol>
        {STAGES.map(([name, note, state], i) => (
          <li key={name} data-open={i === open ? '' : undefined}>
            <button aria-expanded={i === open} onClick={() => setOpen(i)} onPointerEnter={(e) => e.pointerType === 'mouse' && setOpen(i)} onFocus={() => setOpen(i)}>
              <span>{state}</span><h3 className="big">{name}</h3><p>{note}</p>
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}
