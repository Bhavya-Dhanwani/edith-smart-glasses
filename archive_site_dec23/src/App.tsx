import { useSmoothScroll } from './features/launch/hooks/useSmoothScroll'
import { Details } from './features/launch/ui/jsx/Details'
import { Film } from './features/launch/ui/jsx/Film'
import { Footer } from './features/launch/ui/jsx/Footer'
import { Hero } from './features/launch/ui/jsx/Hero'
import { Origin } from './features/launch/ui/jsx/Origin'
import { Parts } from './features/launch/ui/jsx/Parts'
import { Progress } from './features/launch/ui/jsx/Progress'
import { Cursor } from './shared/ui/jsx/Cursor'
import { Nav } from './shared/ui/jsx/Nav'

export default function App() {
  useSmoothScroll()
  return (
    <>
      <Nav />
      <main>
        <Hero />
        <Film />
        <Details />
        <Parts />
        <Origin />
        <Progress />
      </main>
      <Footer />
      <Cursor />
    </>
  )
}
