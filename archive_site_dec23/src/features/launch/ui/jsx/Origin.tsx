import css from '../css/Origin.module.css'
import { SoundFilm } from './SoundFilm'

export function Origin() {
  return (
    <section className={css.origin}>
      <h2 data-reveal>I saw it in a film. I wanted it on my desk.</h2>
      <SoundFilm src="/media/reel.mp4" label="Every part of the glasses flies into place: boards, wires, then the printed shells close around them" />
      <p>So I drew one, wired it and started building it, part by part.</p>
    </section>
  )
}
