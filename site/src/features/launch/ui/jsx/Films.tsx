import build from '../../../../assets/reel-build.mp4'
import buildLight from '../../../../assets/reel-build-light.mp4'
import buildStill from '../../../../assets/reel-build.webp'
import edith from '../../../../assets/reel-edith.mp4'
import edithLight from '../../../../assets/reel-edith-light.mp4'
import edithStill from '../../../../assets/reel-edith.webp'
import hologram from '../../../../assets/reel-hologram.mp4'
import hologramLight from '../../../../assets/reel-hologram-light.mp4'
import hologramStill from '../../../../assets/reel-hologram.webp'
import suit from '../../../../assets/reel-suit.mp4'
import suitLight from '../../../../assets/reel-suit-light.mp4'
import suitStill from '../../../../assets/reel-suit.webp'
import armours from '../../../../assets/still-armours.webp'
import arms from '../../../../assets/still-arms.webp'
import desk from '../../../../assets/still-desk.webp'
import glasses from '../../../../assets/still-glasses.webp'
import hand from '../../../../assets/still-hand.webp'
import reactor from '../../../../assets/still-reactor.webp'
import sketch from '../../../../assets/still-sketch.webp'
import spark from '../../../../assets/still-spark.webp'
import sphere from '../../../../assets/still-sphere.webp'
import css from '../css/Moment.module.css'
import { Moment, type Sound } from './Moment'

/** Left, top and width, as a share of the window. The film takes 0 to 100, the stills hang around it. */
const WALL: [string, number, number, number][] = [
  [armours, -94, -70, 80], [sphere, -8, -58, 60], [hand, 58, -76, 88],
  [spark, -90, 2, 84], [glasses, -72, 64, 66], [arms, 106, 4, 86], [sketch, 106, 67, 60],
  [desk, -20, 112, 72], [reactor, 58, 112, 66],
]

/** The small floating screen grows until it is all you see. */
export const Hologram = ({ sound }: { sound: Sound }) => <Moment kind="screen" src={hologram} light={hologramLight} still={hologramStill} label="Film: Tony Stark working with holograms" sound={sound} />

/** The film shows through the letters. Scrolling flies through the I and into the glasses. */
export const Edith = ({ sound }: { sound: Sound }) => (
  <Moment kind="letters" src={edith} light={edithLight} still={edithStill} label="Film: Peter Parker puts on the EDITH glasses" sound={sound}>
    <div className={css.cut} aria-hidden="true"><span className="big">EDITH</span></div>
  </Moment>
)

/** Stills from the films hang around the workshop. Scrolling moves into the middle one. */
export const Workshop = ({ sound }: { sound: Sound }) => (
  <Moment kind="wall" src={build} light={buildLight} still={buildStill} label="Film: building at the workbench" sound={sound}>
    {WALL.map(([src, x, y, w]) => <img key={src} src={src} alt="" loading="lazy" style={{ left: `${x}%`, top: `${y}%`, width: `${w}%` }} />)}
  </Moment>
)

/** Black blinds pull away, up and down in turn. */
export const Suit = ({ sound }: { sound: Sound }) => (
  <Moment kind="blinds" src={suit} light={suitLight} still={suitStill} label="Film: testing the suit" sound={sound}>
    <div className={css.blinds} aria-hidden="true"><i /><i /><i /><i /><i /><i /></div>
  </Moment>
)
