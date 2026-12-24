import { useEffect, useRef, useState } from 'react'
import css from '../css/SoundFilm.module.css'

/** A film that plays while in view. Browsers only allow silent autoplay, so sound is one tap away. */
export function SoundFilm({ src, label }: { src: string; label: string }) {
  const video = useRef<HTMLVideoElement>(null)
  const [muted, setMuted] = useState(true)
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches

  useEffect(() => {
    const el = video.current!
    const seen = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) el.pause()
      else if (!still) el.play().catch(() => {})
    }, { threshold: 0.3 })
    seen.observe(el)
    return () => seen.disconnect()
  }, [still])

  /** Turning sound on restarts the film, so the music lines up from the first cut. */
  const toggleSound = () => {
    const el = video.current!
    if (muted) el.currentTime = 0
    void el.play()
    setMuted(!muted)
  }

  return (
    <div className={css.player}>
      <video ref={video} src={src} muted={muted} loop playsInline preload="metadata" onClick={toggleSound} data-cursor={muted ? 'Sound on' : 'Sound off'} aria-label={label} />
      <button onClick={toggleSound} aria-pressed={!muted}>
        <i data-on={!muted} aria-hidden="true"><b /><b /><b /></i>{muted ? 'Sound on' : 'Sound off'}
      </button>
    </div>
  )
}
