import type { PointerEvent } from 'react'
import css from '../css/Details.module.css'

const DETAILS = [
  { img: 'camera', alt: 'Camera block beside the left lens', title: 'It sees', text: 'A 3 MP camera records 1080p at 30 fps to a memory card, and hands the AI a photo when you ask. Recording doesn’t stop for the photo.' },
  { img: 'optics', alt: 'Inside of the frame, with a small angled glass behind each lens', title: 'It shows', text: 'A tiny screen hides beside each lens. A thin glass at 45° bounces it to your eye, so text floats a metre or two ahead.' },
  { img: 'temple', alt: 'Side view of the slim arm and the battery pod behind the ear', title: 'It speaks', text: 'A speaker sits by each ear. The boards sit in arms 12 mm thick, the batteries behind your ears, and a slide switch cuts power to the mics.' },
]

/** The photo leans towards the pointer. */
const lean = (e: PointerEvent<HTMLDivElement>) => {
  const box = e.currentTarget.getBoundingClientRect()
  e.currentTarget.style.setProperty('--x', String((e.clientX - box.left) / box.width - 0.5))
  e.currentTarget.style.setProperty('--y', String((e.clientY - box.top) / box.height - 0.5))
}

export function Details() {
  return (
    <section id="details" className={css.details}>
      <h2 data-reveal>Everything is on your face. Nothing is in your hands.</h2>
      <div className={css.grid}>
        {DETAILS.map((d) => (
          <figure key={d.img} data-reveal>
            <div className={css.tile} onPointerMove={lean}><img src={`/media/${d.img}.webp`} alt={d.alt} loading="lazy" /></div>
            <figcaption><h3>{d.title}</h3><p>{d.text}</p></figcaption>
          </figure>
        ))}
      </div>
    </section>
  )
}
