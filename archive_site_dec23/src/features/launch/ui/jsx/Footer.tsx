import { useRef, useState, type FormEvent } from 'react'
import Magnet from '../../../../shared/ui/jsx/Magnet'
import VariableProximity from '../../../../shared/ui/jsx/VariableProximity'
import css from '../css/Footer.module.css'

const EMAIL = 'hello@bhavyadhanwani.dev'

export function Footer() {
  const dialog = useRef<HTMLDialogElement>(null)
  const title = useRef<HTMLHeadingElement>(null)
  const [copied, setCopied] = useState(false)

  /** No mail server here: the message opens ready to send in Gmail or the visitor's mail app. */
  const send = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    const body = encodeURIComponent(`${data.get('message')}\n\n${data.get('name')}`)
    const app = (e.nativeEvent as SubmitEvent).submitter?.getAttribute('value') === 'app'
    if (app) location.href = `mailto:${EMAIL}?subject=EDITH&body=${body}`
    else window.open(`https://mail.google.com/mail/?view=cm&fs=1&to=${EMAIL}&su=EDITH&body=${body}`, '_blank', 'noopener')
  }
  const copy = async () => {
    await navigator.clipboard.writeText(EMAIL)
    setCopied(true)
    setTimeout(() => setCopied(false), 1800)
  }

  return (
    <footer className={css.footer}>
      <h2 ref={title}><VariableProximity label="Want to know when it speaks?" containerRef={title} radius={190} falloff="gaussian" fromFontVariationSettings="'wght' 500" toFontVariationSettings="'wght' 900" /></h2>
      <div className={css.actions}>
        <Magnet padding={60} magnetStrength={5}><button className={css.pill} onClick={() => dialog.current?.showModal()}>Write to me</button></Magnet>
        <button className={css.copy} onClick={copy} aria-live="polite">{copied ? 'Copied' : EMAIL}</button>
      </div>
      <div className={css.links}>
        <span>Built by <a href="https://www.bhavyadhanwani.dev">Bhavya Dhanwani</a></span>
        <a href="https://edith.bhavyadhanwani.dev">Full build notes</a>
        <a href="https://github.com/Bhavya-Dhanwani">GitHub</a>
      </div>

      <dialog ref={dialog} className={css.dialog} aria-labelledby="write" data-lenis-prevent onClick={(e) => { if (e.target === dialog.current) dialog.current.close() }}>
        <form onSubmit={send}>
          <header><h3 id="write">Write to me</h3><button type="button" onClick={() => dialog.current?.close()}>Close</button></header>
          <label>Your name<input name="name" autoComplete="name" required maxLength={80} /></label>
          <label>Message<textarea name="message" rows={4} required maxLength={1200} /></label>
          <div className={css.send}>
            <button className={css.pill} value="gmail">Open in Gmail</button>
            <button className={css.copy} value="app">Use my mail app</button>
          </div>
        </form>
      </dialog>
    </footer>
  )
}
