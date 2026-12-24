import { flushSync } from 'react-dom'
import { useState, type MouseEvent } from 'react'
import css from '../css/Nav.module.css'

export function Nav() {
  const [theme, setTheme] = useState(document.documentElement.dataset.theme)

  /** The new theme opens as a circle from the switch; browsers without view transitions just swap. */
  const toggle = async (e: MouseEvent<HTMLButtonElement>) => {
    const next = theme === 'dark' ? 'light' : 'dark'
    const apply = () => {
      document.documentElement.dataset.theme = localStorage.theme = next
      flushSync(() => setTheme(next))
    }
    if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return apply()
    const box = e.currentTarget.getBoundingClientRect()
    const at = `${box.x + box.width / 2}px ${box.y + box.height / 2}px`
    await document.startViewTransition(apply).ready
    document.documentElement.animate(
      { clipPath: [`circle(0 at ${at})`, `circle(150vmax at ${at})`] },
      { duration: 900, easing: 'cubic-bezier(.6,0,.2,1)', pseudoElement: '::view-transition-new(root)' },
    )
  }

  return (
    <header className={css.nav}>
      <i className={css.line} aria-hidden="true" />
      <a href="#top" className={css.logo}>EDITH</a>
      <nav aria-label="Main">
        <a href="#details"><span data-text="Details">Details</span></a>
        <a href="#parts"><span data-text="Parts">Parts</span></a>
        <a href="#progress"><span data-text="Progress">Progress</span></a>
      </nav>
      <button className={css.theme} onClick={toggle} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}><i /></button>
    </header>
  )
}
