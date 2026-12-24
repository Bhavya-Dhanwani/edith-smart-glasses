import { useEffect, useRef, type ReactNode } from 'react'
import css from '../css/Moment.module.css'
import { Bars } from './Bits'

export interface Sound { on: boolean; toggle: () => void }

/** A film that fills the window while you scroll. It is silent itself: its song is part of the page's soundtrack, which also keeps the picture in time. Each kind arrives in its own way: out of a small screen, through the letters, out of a wall of stills, or from behind blinds. */
export function Moment({ kind, src, still, label, sound, children }: { kind: 'screen' | 'letters' | 'wall' | 'blinds'; src: string; still: string; label: string; sound: Sound; children?: ReactNode }) {
  const film = useRef<HTMLVideoElement>(null)
  useEffect(() => {
    const el = film.current!; const still = matchMedia('(prefers-reduced-motion: reduce)').matches
    const watch = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) el.pause()
      else if (!still) el.play().catch(() => {})
    }, { threshold: 0.35 })
    watch.observe(el.closest('section')!.firstElementChild!)
    /** Start loading a film a screen before you reach it, so it is ready to play. */
    const near = new IntersectionObserver(([e]) => { if (e.isIntersecting) { el.preload = 'auto'; near.disconnect() } }, { rootMargin: '100% 0px' })
    near.observe(el.closest('section')!)
    return () => { watch.disconnect(); near.disconnect() }
  }, [])

  return (
    <section className={css.moment} data-kind={kind} data-solid aria-label={label}>
      <div className={css.stage} data-hint={sound.on ? 'Click to mute' : 'Click for sound'} onClick={sound.toggle}>
        <div className={css.frame}>
          <video ref={film} src={src} poster={still} muted loop playsInline preload="none" aria-hidden="true" />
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
