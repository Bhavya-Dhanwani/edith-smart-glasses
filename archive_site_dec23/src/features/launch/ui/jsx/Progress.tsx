import css from '../css/Progress.module.css'

const STAGES = [
  { name: 'Order the parts', note: 'Almost everything is here', state: 'Done' },
  { name: 'Test the display optics', note: 'Focus distance, and brightness outdoors', state: 'Next' },
  { name: 'Test every part on a breadboard', note: 'Mics, speakers, screens, camera', state: 'Next' },
  { name: 'Write the firmware', note: 'Wake word, answers, snapshots', state: 'Next' },
  { name: 'Print the frame', note: 'Last, once the real parts are measured', state: 'Later' },
  { name: 'Assemble and tune', note: 'Then measure real battery life and speed', state: 'Later' },
]

export function Progress() {
  return (
    <section id="progress" className={css.progress}>
      <h2 data-reveal>Where it stands today.</h2>
      <ol>
        {STAGES.map((s) => (
          <li key={s.name} data-state={s.state} data-reveal><h3>{s.name}</h3><p>{s.note}</p><span>{s.state}</span></li>
        ))}
      </ol>
    </section>
  )
}
