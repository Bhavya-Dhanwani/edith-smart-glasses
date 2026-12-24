import { useEffect, useRef, useState, type KeyboardEvent } from 'react'

/** Estimated steps of one voice question, from the project's own speed table (upper end, about 3 s). */
export const STEPS = [
  { name: 'Hear', detail: 'Two mics catch your voice', ms: 400 },
  { name: 'Send', detail: 'Audio goes out over your phone hotspot', ms: 500 },
  { name: 'Think', detail: 'An AI model on Groq or Mistral works it out', ms: 1300 },
  { name: 'Speak', detail: 'Both speakers answer at your ears', ms: 600 },
  { name: 'Show', detail: 'The text lands on the lens', ms: 200 },
]

/** Hold to talk, release to answer. step: -1 idle, 0..4 running, 5 answered. */
export function useAsk() {
  const [holding, setHolding] = useState(false)
  const [step, setStep] = useState(-1)
  const timers = useRef<number[]>([])
  const stop = () => { timers.current.forEach(clearTimeout); timers.current = [] }
  useEffect(() => stop, [])

  const press = () => { stop(); setStep(-1); setHolding(true) }
  const release = () => {
    if (!holding) return
    setHolding(false)
    let at = 0
    STEPS.forEach((s, i) => {
      timers.current.push(window.setTimeout(() => setStep(i), at))
      at += s.ms
    })
    timers.current.push(window.setTimeout(() => setStep(STEPS.length), at))
  }
  const isKey = (e: KeyboardEvent) => e.key === ' ' || e.key === 'Enter'
  return {
    holding, step,
    bind: {
      onPointerDown: press, onPointerUp: release, onPointerLeave: release, onPointerCancel: release, onBlur: release,
      onKeyDown: (e: KeyboardEvent) => { if (isKey(e) && !e.repeat) { e.preventDefault(); press() } },
      onKeyUp: (e: KeyboardEvent) => { if (isKey(e)) release() },
    },
  }
}
