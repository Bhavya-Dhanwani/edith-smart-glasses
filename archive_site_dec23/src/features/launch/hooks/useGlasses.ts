import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useEffect, useRef, useState } from 'react'
import { GlassesScene, type FrameInfo } from './GlassesScene'
import { prefersReducedMotion } from './useSmoothScroll'

/** Binds a pinned section's scroll progress to a GlassesScene. `failed` means no WebGL: show a still. */
export function useGlasses(mode: 'wear' | 'explode', onFrame: (info: FrameInfo, progress: number) => void) {
  const section = useRef<HTMLElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const callback = useRef(onFrame)
  const live = useRef<GlassesScene | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => { callback.current = onFrame })

  useEffect(() => {
    const still = prefersReducedMotion()
    let scene: GlassesScene
    try {
      scene = new GlassesScene(canvas.current!, mode, still)
    } catch {
      setFailed(true)
      return
    }
    live.current = scene
    scene.onFrame = (info) => callback.current(info, scene.progress)
    scene.load().catch(() => setFailed(true))
    const root = document.documentElement
    const paint = () => scene.setTheme(root.dataset.theme === 'dark')
    paint()
    const theme = new MutationObserver(paint)
    theme.observe(root, { attributeFilter: ['data-theme'] })
    const trigger = ScrollTrigger.create({
      trigger: section.current,
      start: 'top top',
      end: 'bottom bottom',
      onUpdate: ({ progress }) => { scene.progress = still ? Math.round(progress) : progress },
    })
    return () => {
      theme.disconnect()
      trigger.kill()
      scene.dispose()
    }
  }, [mode])

  const focus = (part: string | null) => { if (live.current) live.current.focus = part }
  return { section, canvas, failed, focus }
}
