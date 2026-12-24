import { useRef, useState } from 'react'
import film from '../../../../assets/build.mp4'
import poster from '../../../../assets/build.webp'
import css from '../css/Build.module.css'
import { Film } from './Film'

/** Start times in seconds. They follow MOVES in film/film.py. */
const STEPS = [
  { at: 0, name: 'Front frame', text: 'Lenses, magnifiers, two small mirrors of thin glass and two screens go in. Then the front clicks on.' },
  { at: 7.4, name: 'Right arm', text: 'The main board, an amplifier, the power switch, a mic and the antenna.' },
  { at: 14, name: 'Left arm', text: 'The camera slides up into its housing. Its board, a power converter and two switches go in behind it.' },
  { at: 23.5, name: 'Hinges', text: 'Both arms click onto the front. The wires pass through the middle of each hinge.' },
  { at: 25.7, name: 'Speakers and batteries', text: 'They sit in the inner plates, with a battery behind each ear. The plates close the arms.' },
  { at: 30.4, name: 'Finished', text: 'Nine printed parts, and not one screw.' },
]
const PARTS: [number, string][] = [
  [0, 'Printed front frame'], [0.6, 'Lenses'], [1.7, 'Magnifiers'], [2.8, 'Angled glass that reflects the screens'], [3.9, 'Screens'], [5.0, 'Wires'], [6.0, 'Snap-on front'],
  [7.4, 'Printed right arm'], [9.0, 'Antenna'], [9.75, 'Amplifier'], [10.5, 'Main board, XIAO ESP32-S3'], [11.25, 'Power switch'], [12.0, 'Microphone'], [12.9, 'Wires'],
  [14.0, 'Printed left arm'], [15.7, 'Microphone'], [16.5, 'Camera'], [17.3, 'Camera ribbon'], [18.1, 'Camera cover'], [19.1, 'Camera board, Luckfox Pico Mini A'], [19.75, 'Power converter'], [20.4, 'Amplifier'], [21.05, 'Mic mute and camera switches'], [22.5, 'Wires'],
  [23.5, 'Arms onto the hinges'], [25.7, 'Inner plates'], [27.0, 'Speakers'], [27.7, 'Batteries'], [28.5, 'Battery covers'], [29.3, 'Inner plates click shut'], [30.4, 'EDITH'],
]

export function Build() {
  const video = useRef<HTMLVideoElement>(null)
  const [time, setTime] = useState(0)
  const now = STEPS.findLastIndex((s) => time >= s.at)
  const go = (at: number) => {
    video.current!.currentTime = at + 0.01
    setTime(at)
    void video.current!.play()
  }

  return (
    <section id="build" className={css.build}>
      <header>
        <h2>I saw it in a film. I wanted it on my desk.</h2>
        <p>So I drew one that clicks together. This is the real build order, from the real 3D model. Pick a step to jump to it.</p>
      </header>
      <div className={css.bench}>
        <div className={css.screen}>
          <Film src={film} poster={poster} size={[1280, 800]} video={video} onTime={setTime} label="The glasses are put together one part at a time: front frame, right arm, left arm, hinges, then speakers and batteries" />
          <p className="big" aria-hidden="true">{PARTS.findLast(([at]) => time >= at)![1]}</p>
        </div>
        <ol>
          {STEPS.map((s, i) => {
            const end = STEPS[i + 1]?.at ?? 33
            return (
              <li key={s.name}>
                <button aria-current={i === now ? 'step' : undefined} onClick={() => go(s.at)}>
                  <i style={{ scale: `${i < now ? 1 : i > now ? 0 : Math.min(1, (time - s.at) / (end - s.at))} 1` }} />
                  <h3>{s.name}</h3>
                  <p>{s.text}</p>
                </button>
              </li>
            )
          })}
        </ol>
      </div>
    </section>
  )
}
