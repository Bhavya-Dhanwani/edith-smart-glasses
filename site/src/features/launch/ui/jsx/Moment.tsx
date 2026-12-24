import { useEffect, useRef, type ReactNode } from 'react'
import css from '../css/Moment.module.css'
import { race, switchRoute, via } from '../../sound/route'
import { Bars } from './Bits'

export interface Sound { on: boolean; toggle: () => void }

/** Slower than this many bytes a second, waiting included, and the sharp films would keep stopping. */
const ENOUGH = 5.5e5
let slow = false, judged = false
/** The 3D model has just been downloaded, so its speed says how good this route is. If it was slow, films and songs come by the other one. */
function judge() {
  const model = (performance.getEntriesByType('resource') as PerformanceResourceTiming[]).find((e) => e.name.includes('.glb') && e.transferSize > 0)
  if (judged || !model) return
  judged = true
  if (model.encodedBodySize / ((model.responseEnd - model.requestStart) / 1000) < ENOUGH) switchRoute()
}

/** A film that fills the window while you scroll. It is silent itself: its song is part of the page's soundtrack, which also keeps the picture in time. Each kind arrives in its own way: out of a small screen, through the letters, out of a wall of stills, or from behind blinds. */
export function Moment({ kind, src, light, still, label, sound, children }: { kind: 'screen' | 'letters' | 'wall' | 'blinds'; src: string; light: string; still: string; label: string; sound: Sound; children?: ReactNode }) {
  const film = useRef<HTMLVideoElement>(null)
  useEffect(() => {
    const el = film.current!; let visible = false; const still = matchMedia('(prefers-reduced-motion: reduce)').matches
    const watch = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) { visible = false; el.pause() }
      else if (!still) { visible = true; el.play().catch(() => {}) }
    }, { threshold: 0.35 })
    watch.observe(el.closest('section')!.firstElementChild!)
    /** Load a film from a screen before you reach it, and stop as soon as it is a screen behind you: films you skip past must not slow down the one you land on. */
    const near = new IntersectionObserver(([e]) => {
      if (e.isIntersecting === el.hasAttribute('src')) return
      if (e.isIntersecting) { judge(); el.src = via(slow || innerWidth < 768 ? light : src); if (visible) el.play().catch(() => {}) }
      else { el.removeAttribute('src'); el.load() }
    }, { rootMargin: '100% 0px' })
    near.observe(el.closest('section')!)
    /** Still waiting after two and a half seconds: take the light copy, by whichever route is quicker, from the same moment. Keep trying until it flows. */
    let wait = 0; const flowing = () => clearTimeout(wait)
    const stuck = () => {
      clearTimeout(wait)
      wait = window.setTimeout(async () => {
        const stalled = () => visible && el.readyState < 3 && el.hasAttribute('src')
        if (!stalled()) return
        slow = true; await race(light)
        if (!stalled()) return
        const at = el.currentTime; el.src = via(light); el.currentTime = at; el.play().catch(() => {}); stuck()
      }, 2500)
    }
    el.addEventListener('waiting', stuck); el.addEventListener('playing', flowing)
    return () => { watch.disconnect(); near.disconnect(); clearTimeout(wait); el.removeEventListener('waiting', stuck); el.removeEventListener('playing', flowing) }
  }, [src, light])

  return (
    <section className={css.moment} data-kind={kind} data-solid aria-label={label}>
      <div className={css.stage} data-hint={sound.on ? 'Click to mute' : 'Click for sound'} onClick={sound.toggle}>
        <div className={css.frame}>
          <video ref={film} poster={still} muted loop playsInline preload="auto" aria-hidden="true" />
          {kind === 'wall' && children}
        </div>
        {kind !== 'wall' && children}
        <button className={css.sound} aria-pressed={sound.on} onClick={(e) => { e.stopPropagation(); sound.toggle() }}>
          <Bars on={sound.on} />{sound.on ? 'Sound off' : 'Sound on'}
        </button>
      </div>
    </section>
  )
}
