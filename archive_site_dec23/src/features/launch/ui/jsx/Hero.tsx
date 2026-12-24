import { useRef, useState } from 'react'
import { useGlasses } from '../../hooks/useGlasses'
import VariableProximity from '../../../../shared/ui/jsx/VariableProximity'
import css from '../css/Hero.module.css'
import { WearerView } from './WearerView'

const clamp = (v: number) => Math.min(1, Math.max(0, v))

/** One pinned shot: the glasses turn round, and the scroll carries you into the lens. */
export function Hero() {
  const copy = useRef<HTMLDivElement>(null)
  const title = useRef<HTMLHeadingElement>(null)
  const view = useRef<HTMLDivElement>(null)
  const [wearing, setWearing] = useState(false)

  const { section, canvas, failed } = useGlasses('wear', ({ lens }, progress) => {
    const inside = progress > 0.84
    setWearing(inside)
    copy.current!.style.opacity = String(1 - clamp(progress * 7))
    copy.current!.style.visibility = progress > 0.16 ? 'hidden' : 'visible'
    view.current!.style.opacity = String(clamp((progress - 0.42) * 8))
    view.current!.style.clipPath = inside ? 'none' : `polygon(${lens.map((p) => `${p.x}px ${p.y}px`).join(',')})`
  })

  return (
    <section id="top" ref={section} className={css.track}>
      <div className={css.stage}>
        {failed && <img className={css.still} src="/media/hero.webp" alt="EDITH smart glasses, front three-quarter view" />}
        <canvas ref={canvas} className={css.canvas} role="img" data-cursor="Drag" aria-label="3D model of the EDITH glasses. Drag to rotate." />
        <div ref={copy} className={css.copy}>
          <h1 ref={title}><VariableProximity label="Glasses that answer back." containerRef={title} radius={190} falloff="gaussian" fromFontVariationSettings="'wght' 500" toFontVariationSettings="'wght' 900" /></h1>
          <p>EDITH hears your question, sees what you see, and puts the answer in front of your eye. I’m building a real pair on a budget of about ₹8,500.</p>
        </div>
        <div ref={view} className={css.view}><WearerView active={wearing} /></div>
      </div>
    </section>
  )
}
