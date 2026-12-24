import { useEffect, useRef, useState } from 'react'

export const QUESTIONS = [
  { ask: 'How far is the Moon?', answer: '384,400 km', more: 'Its light takes 1.3 seconds.' },
  { ask: 'How wide is it?', answer: '3,474 km', more: 'About a quarter as wide as Earth.' },
  { ask: 'Who walked on it first?', answer: 'Neil Armstrong', more: 'Apollo 11, July 1969.' },
]

/** Estimated steps of one voice question on a 4G hotspot, from the project's own speed table (upper end). */
export const STEPS = [
  { name: 'Hear', detail: 'Two mics catch your voice', ms: 400 },
  { name: 'Send', detail: 'It goes out over your phone’s hotspot', ms: 500 },
  { name: 'Think', detail: 'An AI model works out the answer', ms: 1300 },
  { name: 'Speak', detail: 'You hear it by your ears', ms: 600 },
  { name: 'Show', detail: 'The text appears on the lens', ms: 200 },
]

/** step: 0..4 while running, STEPS.length once answered. Starts answered, so the lens is never empty. */
export function useAsk() {
  const [question, setQuestion] = useState(0)
  const [step, setStep] = useState(STEPS.length)
  const timers = useRef<number[]>([])
  const stop = () => timers.current.forEach(clearTimeout)
  useEffect(() => stop, [])

  const ask = (i: number) => {
    stop()
    setQuestion(i)
    setStep(0)
    let at = 0
    timers.current = STEPS.map((s, n) => window.setTimeout(() => setStep(n + 1), at += s.ms))
  }
  return { question, step, ask }
}
