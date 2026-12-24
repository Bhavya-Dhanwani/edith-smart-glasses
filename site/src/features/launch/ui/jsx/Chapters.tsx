import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import launch from '../../../../assets/launch.mp4'
import launchPoster from '../../../../assets/launch.webp'
import launchTall from '../../../../assets/launch-tall.mp4'
import launchTallPoster from '../../../../assets/launch-tall.webp'
import { COUNT } from '../../scene/parts'
import css from '../css/Chapters.module.css'
import bits from '../css/Bits.module.css'
import { Bars, Roll, Stretch } from './Bits'
import { Film } from './Film'
import { Hologram } from './Films'
import type { Sound } from './Moment'

export function Nav({ sound }: { sound: Sound }) {
  return (
    <header className={css.nav}>
      <a href="#top"><Roll>EDITH</Roll></a>
      <nav aria-label="Main"><a href="#try"><Roll>Try it</Roll></a><a href="#build"><Roll>Parts</Roll></a><a href="#contact"><Roll>Contact</Roll></a>
        <button aria-pressed={sound.on} aria-label="Music" onClick={sound.toggle}><Bars on={sound.on} /><span>Music<span> {sound.on ? 'on' : 'off'}</span></span></button></nav>
    </header>
  )
}

export function Hero() {
  const dialog = useRef<HTMLDialogElement>(null)
  const [open, setOpen] = useState(false)
  const tall = open && matchMedia('(max-width: 640px) and (orientation: portrait)').matches
  return (
    <section id="top" className={css.hero} data-shot="hero" data-hint="Drag me">
      <Stretch text="EDITH" className={css.name} />
      <div className={css.foot}>
        <h1>Smart glasses that answer.</h1>
        <button className={bits.button} onClick={() => { setOpen(true); dialog.current!.showModal() }}><Roll>Watch the film</Roll></button>
      </div>
      <dialog ref={dialog} className={css.film} aria-label="Launch film" onClose={() => setOpen(false)} onClick={(e) => e.target === e.currentTarget && dialog.current!.close()}>
        {open && <Film src={tall ? launchTall : launch} poster={tall ? launchTallPoster : launchPoster} size={tall ? [720, 1280] : [1280, 720]}
          label="Light moves over the glasses, then the camera up close, the Moon through the lens with its distance, and the speaker beside the ear" />}
        <button className={bits.button} onClick={() => dialog.current!.close()}><Roll>Close</Roll></button>
      </dialog>
    </section>
  )
}

/** Sees, shows, speaks. The words slide past while the glasses turn to the part they are about. */
export function Senses({ sound, onLoud }: { sound: Sound; onLoud: (loud: boolean) => void }) {
  const canSpeak = useSyncExternalStore(() => () => {}, () => 'speechSynthesis' in window, () => false)
  useEffect(() => () => { if (canSpeak) speechSynthesis.cancel() }, [canSpeak])
  const speak = () => {
    speechSynthesis.cancel()
    const line = new SpeechSynthesisUtterance('Hello. I am Edith. The Moon is 384,400 kilometres away.')
    line.onstart = () => onLoud(true); line.onend = line.onerror = () => onLoud(false)
    speechSynthesis.speak(line)
  }
  return (
    <>
      <section className={css.sense} data-shot="sees"><h2>It<br />sees</h2><p>One camera, beside your left eye.</p></section>
      <section className={`${css.sense} ${css.right}`} data-shot="shows"><h2>It<br />shows</h2><p>Hidden screens. Angled glass. Text floating in front of you.</p></section>
      <Hologram sound={sound} />
      <section className={css.sense} data-shot="speaks">
        <h2>It<br />speaks</h2><p>A small speaker by each ear.</p>
        {canSpeak && <button className={bits.button} onClick={speak}><Roll>Hear it</Roll></button>}
      </section>
    </>
  )
}

/** Apart, then together again. The counter is written to directly, because it changes while scrolling. */
export function Build({ counter }: { counter: React.RefObject<HTMLSpanElement | null> }) {
  return (
    <section id="build" className={css.build}>
      <div className={css.apart} data-shot="apart"><h2>{COUNT} parts.<br />No screws.</h2><p>Point at one. Scroll to build it.</p></div>
      <div className={css.count} aria-hidden="true"><span className="big" ref={counter}>1</span><span>of {COUNT} in place</span></div>
      <div className={css.together} data-shot="together" />
    </section>
  )
}

const EMAIL = 'hello@bhavyadhanwani.dev'
const MAILTO = `mailto:${EMAIL}?subject=EDITH`
export function Contact() {
  return (
    <footer id="contact" className={css.contact} data-shot="contact">
      <a href={MAILTO} aria-label="Write to me"><Stretch text="Write to me" /></a>
      <div className={css.links}>
        <a className={bits.button} href={MAILTO}><Roll>Email me</Roll></a>
        <p><a href="https://www.bhavyadhanwani.dev"><Roll>Bhavya Dhanwani</Roll></a><a href="https://edithresearch.bhavyadhanwani.dev"><Roll>Build notes</Roll></a><a href="https://github.com/Bhavya-Dhanwani"><Roll>GitHub</Roll></a></p>
      </div>
    </footer>
  )
}
