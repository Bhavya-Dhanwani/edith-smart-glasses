import { useState } from 'react'
import glasses from '../../../../assets/glasses.webp'
import sees from '../../../../assets/sees.webp'
import speaks from '../../../../assets/speaks.webp'
import css from '../css/Sections.module.css'

export function Nav() {
  return (
    <header className={css.nav}>
      <a href="#top" className={css.logo}>EDITH</a>
      <nav aria-label="Main"><a href="#try">Try it</a><a href="#build">Build</a><a href="#progress">Progress</a></nav>
    </header>
  )
}

/** The name fills the screen and the glasses sit in front of it. */
export function Hero() {
  return (
    <section id="top" className={css.hero}>
      <div className={css.stage}>
        <span className={`big ${css.name}`} aria-hidden="true">EDITH</span>
        <img src={glasses} width={2064} height={724} fetchPriority="high" alt="EDITH, a pair of dark 3D-printed smart glasses with a camera beside the left lens" />
      </div>
      <div className={css.intro}>
        <h1>Ask out loud. Read the answer in front of your eye.</h1>
        <div>
          <p>EDITH is a pair of smart glasses with a camera, two tiny screens and a voice. I’m building it myself on a budget of about ₹8,500.</p>
          <a href="#build" className={css.button}>See how it goes together</a>
        </div>
      </div>
    </section>
  )
}

/** Seen from above. Positions follow the model: screen, magnifier and 45° glass sit on one line, the eye behind the glass. */
function LightPath() {
  return (
    <svg viewBox="0 0 720 400" role="img" aria-label="Seen from above: the screen shines sideways through a magnifier onto a glass at 45 degrees, which turns the light towards your eye. The world stays visible through the same glass.">
      <path d="M200 20V292" className={css.world} />
      <path d="M592 150H200V292M592 132H182V292M592 168H218V292" className={css.ray} />
      <path d="M70 76Q200 44 330 76" className={css.part} />
      <path d="M140 90L260 210" className={css.glass} />
      <path d="M436 92Q470 150 436 208Q402 150 436 92Z" className={css.part} />
      <rect x="592" y="94" width="16" height="112" className={css.solid} />
      <circle cx="200" cy="336" r="44" className={css.part} /><path d="M172 302Q200 280 228 302" className={css.solid} />
      <g><text x="624" y="155">Screen</text><text x="436" y="78" textAnchor="middle">Magnifier</text><text x="276" y="222">Glass at 45°</text><text x="260" y="342">Your eye</text><text x="218" y="32">The world</text></g>
    </svg>
  )
}

/** Three full screens. On large windows each one slides over the last. */
export function How() {
  return (
    <div className={css.how}>
      <section>
        <img src={sees} width={2000} height={1250} loading="lazy" alt="The camera beside the left lens, up close" />
        <h2>It sees</h2>
        <p>A 3 MP camera records 1080p video to a memory card, and gives the AI a photo when you ask about something in front of you.</p>
      </section>
      <section className={css.shows}>
        <LightPath />
        <h2>It shows</h2>
        <p>A tiny screen hides beside each lens. A thin glass at 45° turns its light towards your eye, so the text seems to float a metre or two ahead of you.</p>
      </section>
      <section>
        <img src={speaks} width={2000} height={1250} loading="lazy" alt="The inside of the right arm, with the speaker holes that sit beside the ear" />
        <h2>It speaks</h2>
        <p>A speaker sits by each ear. Two mics listen for you, and a slide switch cuts their power when you want them off.</p>
      </section>
    </div>
  )
}

const FIGURES = [['187 g', 'on your face'], ['12 mm', 'thick arms'], ['9', 'printed parts'], ['0', 'screws'], ['3 s', 'to an answer'], ['₹8,500', 'budget']]
const FACTS = [
  ['Screens', 'Two, 0.85 inch each'], ['Camera', '3 MP, 1080p at 30 fps'], ['Boards', 'XIAO ESP32-S3 and Luckfox Pico Mini A'],
  ['Battery', '840 mAh: 1.3 to 1.7 hours with the camera on, 3 to 4 with it off'], ['Charging', '8 to 9 hours over USB-C'], ['Width', '193 mm'],
]

export function Facts() {
  return (
    <section className={css.facts}>
      <h2>The numbers, including the bad ones</h2>
      <dl className={css.figures}>{FIGURES.map(([n, what]) => <div key={what}><dt>{what}</dt><dd className="big">{n}</dd></div>)}</dl>
      <div className={css.small}>
        <p>It is heavy, and the battery is short. Weight, battery life, charging and answer time are calculated from the design. I’ll replace them once I can measure a real pair.</p>
        <dl>{FACTS.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      </div>
    </section>
  )
}

const STAGES = [
  ['Order the parts', 'Almost everything is here', 'Done'],
  ['Test the display', 'Focus distance, and brightness outdoors', 'Next'],
  ['Test every part on a breadboard', 'Mics, speakers, screens and camera', 'Next'],
  ['Write the firmware', 'Wake word, answers and photos', 'Next'],
  ['Print the frame', 'After the real parts are measured', 'Later'],
  ['Put it together', 'Then measure real battery life and speed', 'Later'],
]

export function Progress() {
  return (
    <section id="progress" className={css.progress}>
      <h2>Designed, not printed yet</h2>
      <ol>{STAGES.map(([name, note, state]) => <li key={name} data-state={state}><h3>{name}</h3><p>{note}</p><span>{state}</span></li>)}</ol>
    </section>
  )
}

const EMAIL = 'hello@bhavyadhanwani.dev'

export function Contact() {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    await navigator.clipboard.writeText(EMAIL)
    setCopied(true)
    setTimeout(() => setCopied(false), 1800)
  }
  return (
    <footer className={css.contact}>
      <p>Want to know when it speaks for the first time?</p>
      <h2><a href={`mailto:${EMAIL}?subject=EDITH`}>Write to me</a></h2>
      <button className={css.button} onClick={copy} aria-live="polite">{copied ? 'Address copied' : `Copy ${EMAIL}`}</button>
      <p><span>Built by <a href="https://www.bhavyadhanwani.dev">Bhavya Dhanwani</a></span><a href="https://edith.bhavyadhanwani.dev">Full build notes</a><a href="https://github.com/Bhavya-Dhanwani">GitHub</a></p>
    </footer>
  )
}
