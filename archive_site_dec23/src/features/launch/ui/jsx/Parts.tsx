import { useRef } from 'react'
import { useGlasses } from '../../hooks/useGlasses'
import css from '../css/Parts.module.css'

const LABELS = [
  { part: 'front_face', name: 'Snap-on front' },
  { part: 'optics', name: 'Screens and magnifiers' },
  { part: 'camera_cover', name: 'Camera cover' },
  { part: 'boards_L', name: 'Boards and battery' },
  { part: 'temple_R', name: '12 mm folding arm' },
]

export function Parts() {
  const tags = useRef<(HTMLLIElement | null)[]>([])
  const { section, canvas, failed, focus } = useGlasses('explode', ({ part }, progress) => {
    LABELS.forEach((l, i) => {
      const tag = tags.current[i]
      if (!tag) return
      const { x, y } = part(l.part)
      tag.style.transform = `translate(${x}px, ${y}px)`
      tag.dataset.on = String(progress > 0.42 + i * 0.05)
    })
  })
  return (
    <section id="parts" ref={section} className={css.track}>
      <div className={css.stage}>
        <h2>Printed. Clicked together. No screws.</h2>
        {failed && <img className={css.canvas} src="/media/hero.webp" alt="EDITH smart glasses" />}
        <canvas ref={canvas} className={css.canvas} role="img" data-cursor="Drag" aria-label="The glasses separating into their parts. Drag to rotate." />
        <ul className={css.tags}>
          {LABELS.map((l, i) => <li key={l.part} ref={(el) => { tags.current[i] = el }} onPointerEnter={() => focus(l.part)} onPointerLeave={() => focus(null)}><span>{l.name}</span></li>)}
        </ul>
      </div>
    </section>
  )
}
