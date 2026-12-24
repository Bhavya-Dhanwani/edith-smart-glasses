/** The numbers behind a change of song. Times are in seconds. */
export interface Song { bpm: number; beats: number; /** For a live band, whose speed drifts: the second each bar starts, end included. */ bars?: number[] }

/** How fast the old song must play to match the new one's beat, counting half and double time as a match. 1 when they are too far apart to bend without sounding wrong. */
export function bend(from: Song, to: Song) {
  const speeds = [0.5, 1, 2].map((k) => (to.bpm * k) / from.bpm)
  const best = speeds.reduce((a, b) => (Math.abs(b - 1) < Math.abs(a - 1) ? b : a))
  return Math.abs(best - 1) <= 0.1 ? best : 1
}

/** How many beats into the song a moment is. Goes on counting through repeats. */
export function beatAt({ bpm, beats, bars }: Song, position: number) {
  if (!bars) return (position * bpm) / 60
  const length = bars[bars.length - 1]; const rounds = Math.floor(position / length); const t = position - rounds * length
  const i = Math.max(0, bars.findIndex((b) => b > t) - 1)
  return rounds * beats + 4 * (i + (t - bars[i]) / (bars[i + 1] - bars[i]))
}

/** When to start bending and when the new song comes in, so that it lands on a beat of the old one: the first beat of a bar, or the very next beat when there is no time to wait. */
export function cue(from: Song, to: Song, position: number, hurry: boolean) {
  const beat = 60 / from.bpm; const speed = bend(from, to); const glide = speed === 1 ? 0 : 2; const bar = hurry ? 1 : 4
  // The new song enters `glide` beats after `start`, so the entry is what has to fall on the bar.
  const now = beatAt(from, position); const entry = Math.ceil((now + 0.2 + glide) / bar) * bar
  const wait = (entry - glide - now) * beat
  return { speed, wait, glide: (2 * glide * beat) / (1 + speed) }
}
