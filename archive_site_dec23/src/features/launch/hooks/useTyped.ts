import { useEffect, useState } from 'react'
import { prefersReducedMotion } from './useSmoothScroll'

/** Types `text` out one character at a time while `active`. */
export function useTyped(text: string, active: boolean) {
  const [count, setCount] = useState(0)
  useEffect(() => {
    if (!active) { setCount(0); return }
    if (prefersReducedMotion()) { setCount(text.length); return }
    setCount(0)
    const id = setInterval(() => setCount((n) => { if (n >= text.length) clearInterval(id); return Math.min(n + 1, text.length) }), 28)
    return () => clearInterval(id)
  }, [text, active])
  return text.slice(0, count)
}
