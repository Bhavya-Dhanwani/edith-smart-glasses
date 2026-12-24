import { Build } from './features/launch/ui/jsx/Build'
import { Film } from './features/launch/ui/jsx/Film'
import { Contact, Facts, Hero, How, Nav, Progress } from './features/launch/ui/jsx/Sections'
import { Lens } from './features/launch/ui/jsx/Lens'
import launch from './assets/launch.mp4'
import launchPoster from './assets/launch.webp'
import launchTall from './assets/launch-tall.mp4'
import launchTallPoster from './assets/launch-tall.webp'

/** Phones held upright get the vertical cut. */
const tall = matchMedia('(max-width: 640px) and (orientation: portrait)').matches

/** #t=1 starts the film a second in, past the fade from black. */
export default function App() {
  return (
    <>
      <Nav />
      <main>
        <Hero />
        <Film src={(tall ? launchTall : launch) + '#t=1'} poster={tall ? launchTallPoster : launchPoster} size={tall ? [720, 1280] : [1280, 720]}
          label="Light moves over the glasses, then the camera up close, then the view through the lens as it answers how far the Moon is, then the speaker beside the ear" />
        <Lens />
        <How />
        <Build />
        <Facts />
        <Progress />
      </main>
      <Contact />
    </>
  )
}
