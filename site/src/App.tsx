import { useEffect, useRef, useState } from 'react'
import type { GlassesScene } from './features/launch/scene/GlassesScene'
import { useScroll } from './features/launch/hooks/useScroll'
import { Ask } from './features/launch/ui/jsx/Ask'
import { Pointer } from './features/launch/ui/jsx/Bits'
import { Build, Contact, Hero, Nav, Senses } from './features/launch/ui/jsx/Chapters'
import { Edith, Suit, Workshop } from './features/launch/ui/jsx/Films'
import { Numbers, Progress } from './features/launch/ui/jsx/Strips'

export default function App() {
  useScroll()
  const canvas = useRef<HTMLCanvasElement>(null)
  const counter = useRef<HTMLSpanElement>(null)
  const scene = useRef<GlassesScene>(null)
  const [on, setOn] = useState(false)
  /** One switch for every film: you hear whichever one you are looking at. */
  const sound = { on, toggle: () => setOn(!on) }
  const [part, setPart] = useState<{ name: string; note: string } | null>(null)

  /** The words show at once. The 3D code loads beside them. */
  useEffect(() => {
    let gone = false
    void (async () => {
      const { GlassesScene } = await import('./features/launch/scene/GlassesScene')
      if (gone) return
      const s = new GlassesScene(canvas.current!, { onPart: setPart, onCount: (n) => { counter.current!.textContent = String(n) } })
      scene.current = s
      if (import.meta.env.DEV) Object.assign(window, { scene: s })
      await s.load()
      canvas.current!.dataset.ready = ''
    })().catch((e) => { console.error('The 3D glasses could not start', e); document.documentElement.dataset.flat = '' })
    return () => { gone = true; scene.current?.dispose(); scene.current = null }
  }, [])

  return (
    <>
      <canvas ref={canvas} className="glasses" role="img" aria-label="EDITH, a pair of dark 3D-printed smart glasses. They turn as you scroll or drag." />
      <Nav />
      <main>
        <Hero />
        <Senses sound={sound} onLoud={(on) => { if (scene.current) scene.current.loud = on ? 1 : 0 }} />
        <Edith sound={sound} />
        <Ask />
        <Build counter={counter} />
        <Workshop sound={sound} />
        <Numbers />
        <Suit sound={sound} />
        <Progress />
      </main>
      <Contact />
      <Pointer part={part} />
    </>
  )
}
