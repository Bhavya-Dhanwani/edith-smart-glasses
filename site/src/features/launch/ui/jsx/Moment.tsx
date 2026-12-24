import { useEffect, useRef, type ReactNode } from 'react'
import css from '../css/Moment.module.css'

export interface Sound { on: boolean; toggle: () => void }

/** A film that fills the window while you scroll. Each kind arrives in its own way: out of a small screen, through the letters, out of a wall of stills, or from behind blinds. */
export function Moment({ kind, src, still, label, sound, children }: { kind: 'screen' | 'letters' | 'wall' | 'blinds'; src: string; still: string; label: string; sound: Sound; children?: ReactNode }) {
  const film = useRef<HTMLVideoElement>(null)
  const visible = useRef(false)
  useEffect(() => {
    const el = film.current!; const still = matchMedia('(prefers-reduced-motion: reduce)').matches
    const watch = new IntersectionObserver(([e]) => {
      visible.current = e.isIntersecting
      if (!e.isIntersecting) el.pause()
      else if (!still) el.play().catch(() => {})
    }, { threshold: 0.35 })
    watch.observe(el.closest('section')!.firstElementChild!)
    /** Start loading a film a screen before you reach it, so it is ready to play. */
    const near = new IntersectionObserver(([e]) => { if (e.isIntersecting) { el.preload = 'auto'; near.disconnect() } }, { rootMargin: '100% 0px' })
    near.observe(el.closest('section')!)
    return () => { watch.disconnect(); near.disconnect() }
  }, [])
  /** Turning the sound on starts this film again, so its song begins at the beginning. */
  useEffect(() => {
    if (sound.on && visible.current) { film.current!.currentTime = 0; film.current!.play().catch(() => {}) }
  }, [sound.on])

  return (
    <section className={css.moment} data-kind={kind} data-solid aria-label={label}>
      <div className={css.stage} data-hint={sound.on ? 'Click to mute' : 'Click for sound'} onClick={sound.toggle}>
        <div className={css.frame}>
          <video ref={film} src={src} poster={still} muted={!sound.on} loop playsInline preload="none" aria-hidden="true" />
          {kind === 'wall' && children}
        </div>
        {kind !== 'wall' && children}
        <button className={css.sound} aria-pressed={sound.on} onClick={(e) => { e.stopPropagation(); sound.toggle() }}>
          <span className={css.bars} aria-hidden="true"><i /><i /><i /><i /></span>{sound.on ? 'Sound off' : 'Sound on'}
        </button>
      </div>
    </section>
  )
}
