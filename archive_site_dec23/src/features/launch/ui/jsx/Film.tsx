import css from '../css/Film.module.css'
import { SoundFilm } from './SoundFilm'

/** The launch film. Phones held upright get the vertical cut. */
export function Film() {
  const tall = matchMedia('(max-width: 640px) and (orientation: portrait)').matches
  return (
    <section className={css.film}>
      <SoundFilm src={tall ? '/media/launch-tall.mp4' : '/media/launch.mp4'} label="Launch film: light moves over the glasses, then the camera up close, then the view through the lens as it answers how far the Moon is, then the speaker by the ear" />
      <p>Animated concept film, made from the real 3D model. The answer on the lens is simulated.</p>
    </section>
  )
}
