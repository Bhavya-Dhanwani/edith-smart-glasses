// Run with: node mix.check.ts
import assert from 'node:assert'
import { beatAt, bend, cue, type Song } from './src/features/launch/sound/mix.ts'

const [hologram, edith, build, suit]: Song[] = [{ bpm: 93, beats: 36 }, { bpm: 90, beats: 28 }, { bpm: 166, beats: 32 }, { bpm: 139, beats: 32 }]
assert(Math.abs(bend(hologram, edith) - 90 / 93) < 1e-9)
assert(Math.abs(bend(edith, build) - 83 / 90) < 1e-9, 'half time counts as a match')
assert.equal(bend(build, suit), 1, 'too far apart to bend')
for (const [a, b] of [[hologram, edith], [edith, build], [build, suit], [suit, build], [build, edith], [edith, hologram]])
  for (let at = 0; at < (a.beats * 60) / a.bpm; at += 0.137) for (const hurry of [false, true]) {
    const { speed, wait, glide } = cue(a, b, at, hurry)
    assert(wait > 0, 'never schedules in the past')
    const entry = ((at + wait + (glide * (1 + speed)) / 2) * a.bpm) / 60; const bar = hurry ? 1 : 4
    assert(Math.abs(entry / bar - Math.round(entry / bar)) < 1e-6, 'the new song lands on the beat')
  }
const live: Song = { bpm: 90, beats: 8, bars: [0, 2, 5] }
assert.deepEqual([0, 1, 2, 3.5, 5, 6].map((t) => beatAt(live, t)), [0, 2, 4, 6, 8, 10], 'counts a drifting band, and through the loop')
console.log('ok')
