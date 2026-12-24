import Lenis from 'lenis'
import 'lenis/dist/lenis.css'
import { useEffect } from 'react'

/** Scroll speed when there is something to look at, and on the way to the next thing. 1 is the browser's own speed. */
const SLOW = 0.4
const FAST = 1.7

const ramp = (x: number, from: number, to: number) => { const k = Math.min(1, Math.max(0, (x - from) / (to - from))); return k * k * (3 - 2 * k) }

/** 0 to 1: how much there is to look at right now. A film counts half while it opens and fully once open. A chapter counts when it is centred. */
function focus() {
  const h = innerHeight; let most = 0
  for (const el of document.querySelectorAll<HTMLElement>('[data-shot], [data-solid]')) {
    const r = el.getBoundingClientRect()
    if (r.bottom < 0 || r.top > h) continue
    let f: number
    if (el.dataset.kind) {
      const opened = -r.top / Math.max(1, r.height - h)
      f = (0.5 * ramp(-r.top / h, -0.3, 0) + 0.5 * ramp(opened, 0.35, 0.55)) * ramp(r.bottom / h, 0.55, 0.95)
    } else f = 1 - ramp(Math.abs(r.top + r.height / 2 - h / 2) / h, 0.12, 0.55)
    most = Math.max(most, f)
  }
  return most
}

/** Smooth scrolling that slows down where there is something to see and speeds up in between. Touch screens keep their own scrolling. */
export function useScroll() {
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const lenis: Lenis = new Lenis({
      autoRaf: true, anchors: true, lerp: 0.085,
      virtualScroll: (e) => {
        if (e.event.type !== 'wheel') return true
        // Something else moved the page, such as the End key: carry on from there, not from where the wheel left it.
        if (Math.abs(lenis.actualScroll - lenis.animatedScroll) > 2) lenis.scrollTo(lenis.actualScroll, { immediate: true, force: true })
        // The page may only run this far behind the wheel, so a hard flick or a slow moment never jumps over a film.
        const ahead = (lenis.targetScroll - lenis.animatedScroll) * Math.sign(e.deltaY); const room = Math.max(0, innerHeight * 0.6 - ahead)
        const step = Math.abs(e.deltaY) * (FAST + (SLOW - FAST) * focus())
        e.deltaY = Math.sign(e.deltaY) * Math.min(step, room)
        return true
      },
    })
    return () => lenis.destroy()
  }, [])
}
