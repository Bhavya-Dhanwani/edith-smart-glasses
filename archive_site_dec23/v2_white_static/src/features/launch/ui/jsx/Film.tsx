import { useEffect, useRef, useState, type RefObject } from 'react'
import css from '../css/Film.module.css'

interface Props {
  src: string
  poster: string
  label: string
  size: [number, number]
  video?: RefObject<HTMLVideoElement | null>
  onTime?: (seconds: number) => void
}

/** Plays while on screen, silently until asked. A pause made by the visitor is respected. */
export function Film({ src, poster, label, size, video, onTime }: Props) {
  const own = useRef<HTMLVideoElement>(null)
  const ref = video ?? own
  const stopped = useRef(matchMedia('(prefers-reduced-motion: reduce)').matches)
  const [playing, setPlaying] = useState(false)
  const [muted, setMuted] = useState(true)

  useEffect(() => {
    const el = ref.current!
    const seen = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) el.pause()
      else if (!stopped.current) el.play().catch(() => {})
    }, { threshold: 0.35 })
    seen.observe(el)
    return () => seen.disconnect()
  }, [ref])

  const togglePlay = () => {
    const el = ref.current!
    stopped.current = !el.paused
    if (el.paused) void el.play()
    else el.pause()
  }
  /** Turning the sound on starts the film again, so the music begins at the beginning. */
  const toggleSound = () => {
    const el = ref.current!
    if (muted) { el.currentTime = 0; stopped.current = false; void el.play() }
    setMuted(!muted)
  }

  return (
    <div className={css.film}>
      <video ref={ref} src={src} poster={poster} width={size[0]} height={size[1]} muted={muted} loop playsInline preload="metadata" aria-label={label}
        onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onTimeUpdate={(e) => onTime?.(e.currentTarget.currentTime)} />
      <div className={css.controls}>
        <button onClick={togglePlay}>{playing ? 'Pause' : 'Play'}</button>
        <button onClick={toggleSound}>{muted ? 'Sound on' : 'Sound off'}</button>
      </div>
    </div>
  )
}
