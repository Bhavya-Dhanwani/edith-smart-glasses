import { useEffect, useRef, useState, type RefObject } from 'react'
import { Soundtrack } from '../sound/Soundtrack'

/** One switch for the whole page. The glasses swell very slightly on every beat. */
export function useSoundtrack(glasses: RefObject<HTMLElement | null>) {
  const track = useRef<Soundtrack>(null)
  const [on, setOn] = useState(false)
  useEffect(() => () => { track.current?.dispose(); track.current = null }, [])
  const toggle = () => {
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches
    track.current ??= new Soundtrack((pulse) => { if (!still && glasses.current) glasses.current.style.scale = String(1 + pulse * 0.016) })
    if (import.meta.env.DEV) Object.assign(window, { track: track.current })
    track.current.set(!on); setOn(!on)
  }
  return { on, toggle }
}
