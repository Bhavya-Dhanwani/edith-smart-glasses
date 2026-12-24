import build from '../../../assets/song-build.m4a'
import edith from '../../../assets/song-edith.m4a'
import hologram from '../../../assets/song-hologram.m4a'
import suit from '../../../assets/song-suit.m4a'
import { beatAt, cue, type Song } from './mix'
import { race, via } from './route'

/** Each file is a film's exact loop with this many seconds of itself added at both ends, so the loop point is clean. */
const EDGE = 0.25
/** Between films the treble above this many hertz is held back a little; on a film nothing is. */
const SOFT = 3200
/** Which song belongs to which film, by the film's data-kind. Speeds are the ones the films were cut to. */
const SONGS: Record<string, Song & { url: string; seconds: number }> = {
  screen: { url: hologram, bpm: (80 * 60) / (1239 / 24), beats: 80, seconds: 1239 / 24 },
  letters: { url: edith, bpm: (80 * 60) / (1280 / 24), beats: 80, seconds: 1280 / 24 },
  wall: { url: build, bpm: (144 * 60) / (1249 / 24), beats: 144, seconds: 1249 / 24 },
  blinds: { url: suit, bpm: (104 * 60) / (1639 / 24), beats: 104, seconds: 1639 / 24,
    bars: [0, 2.705, 5.365, 8, 10.655, 13.31, 15.91, 18.545, 21.205, 23.885, 26.48, 29.12, 31.755, 34.435, 37.015, 39.65, 42.3, 44.945, 47.505, 50.04, 52.565, 55.105, 57.635, 60.395, 63.055, 65.625, 68.305] },
}

interface Deck { name: string; song: Song & { seconds: number }; source: AudioBufferSourceNode; low: BiquadFilterNode; high: BiquadFilterNode; gain: GainNode; echo: GainNode; startedAt: number }

/** Slide towards a value, but only when it has moved enough to hear: this runs on every frame. */
const aims = new WeakMap<AudioParam, number>()
const aim = (p: AudioParam, to: number, now: number, slow: number) => { if (Math.abs(to - (aims.get(p) ?? -1)) > Math.abs(to) * 0.02) { aims.set(p, to); p.setTargetAtTime(to, now, slow) } }
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const ramp = (x: number, from: number, to: number) => { const k = clamp((x - from) / (to - from)); return k * k * (3 - 2 * k) }

/** One soundtrack for the whole page. The nearest film's song plays, softer between films and open on them. Songs change on the beat, and the films follow the music. */
export class Soundtrack {
  private ctx = new AudioContext({ latencyHint: 'playback' })
  private out = this.ctx.createGain()
  private echo = this.ctx.createDelay(2)
  private buffers = new Map<string, Promise<AudioBuffer>>()
  private deck: Deck | null = null
  private busyUntil = 0
  private loading = false
  private on = false
  private frame = 0
  private seekAfter = 0
  private rest = 0
  private onBeat: (pulse: number) => void

  constructor(onBeat: (pulse: number) => void) {
    this.onBeat = onBeat
    const limiter = this.ctx.createDynamicsCompressor(); const again = this.ctx.createGain()
    limiter.threshold.value = -3; limiter.ratio.value = 20; limiter.attack.value = 0.002; limiter.release.value = 0.12
    this.out.gain.value = 0; again.gain.value = 0.5
    this.echo.connect(again).connect(this.echo); this.echo.connect(this.out)
    this.out.connect(limiter).connect(this.ctx.destination)
    document.addEventListener('visibilitychange', this.sleep)
  }

  /** Must first be called from a click: browsers keep a page silent until then. */
  set(on: boolean) {
    this.on = on; clearTimeout(this.rest)
    aim(this.out.gain, on ? 0.5 : 0, this.ctx.currentTime, 0.12)
    if (on) { void this.ctx.resume(); this.frame ||= requestAnimationFrame(this.tick) }
    else this.rest = window.setTimeout(() => void this.ctx.suspend(), 700)
  }

  dispose() {
    cancelAnimationFrame(this.frame); clearTimeout(this.rest); document.removeEventListener('visibilitychange', this.sleep); void this.ctx.close()
  }

  private sleep = () => { if (this.on) void (document.hidden ? this.ctx.suspend() : this.ctx.resume()) }

  /** A song that has not arrived after 7 seconds is asked for again by whichever route is quicker. */
  private async fetch(url: string) {
    for (let tries = 0; ; tries++) try {
      const r = await fetch(via(url), tries < 3 ? { signal: AbortSignal.timeout(7000) } : {})
      return new Response(await r.arrayBuffer(), r)
    } catch (e) { if (tries > 2) throw e; await race(url) }
  }

  private load(name: string) {
    let buffer = this.buffers.get(name)
    if (!buffer) {
      buffer = this.fetch(SONGS[name].url).then((r) => { if (!r.ok) throw new Error(`${r.status} for the ${name} song`); return r.arrayBuffer() }).then((b) => this.ctx.decodeAudioData(b))
      buffer.catch(() => setTimeout(() => this.buffers.delete(name), 3000)) // try again later
      this.buffers.set(name, buffer)
    }
    return buffer
  }

  /** The nearest film, and 0 to 1 how open it is. */
  private look() {
    const h = innerHeight; const films = [...document.querySelectorAll<HTMLElement>('[data-kind]')].map((el) => {
      const r = el.getBoundingClientRect(); const away = Math.max(0, r.top - h / 2, h / 2 - r.bottom) / h
      const travel = r.height - h; const opened = travel > 1 ? ramp(-r.top / travel, 0, 0.5) : ramp(r.top / h, 0.7, 0.1)
      // A little stickiness, so resting halfway between two films does not flip back and forth.
      return { el, name: el.dataset.kind!, away: away - (this.deck?.name === el.dataset.kind ? 0.15 : 0), open: opened * ramp(r.bottom / h, 0.1, 0.9) }
    })
    return { films, near: films.reduce((a, b) => (b.away < a.away ? b : a)) }
  }

  private armed = true

  private play(name: string, buffer: AudioBuffer, when: number): Deck {
    const { ctx } = this; const song = SONGS[name]; const source = ctx.createBufferSource()
    source.buffer = buffer; source.loop = true; source.loopStart = EDGE; source.loopEnd = EDGE + song.seconds
    const low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = SOFT; low.Q.value = 0.8
    const high = ctx.createBiquadFilter(); high.type = 'highpass'; high.frequency.value = 10
    const gain = ctx.createGain(); gain.gain.value = 0; const echo = ctx.createGain(); echo.gain.value = 0
    source.connect(low).connect(high).connect(gain).connect(this.out); high.connect(echo).connect(this.echo)
    source.start(when, EDGE)
    return { name, song, source, low, high, gain, echo, startedAt: when }
  }

  /** Seconds into the song, as heard right now. */
  private position(deck: Deck) { return this.ctx.currentTime - deck.startedAt }

  /** Bring the next song in on the beat. The old one bends to its speed and gives up its bass. When the speeds are too far apart, it leaves as an echo. */
  private change(name: string, buffer: AudioBuffer, hurry: boolean) {
    const { ctx, deck: old } = this; const song = SONGS[name]
    if (!old) { this.deck = this.play(name, buffer, ctx.currentTime + 0.08); this.deck.gain.gain.setTargetAtTime(1, ctx.currentTime + 0.08, 0.5); return }
    const { speed, wait, glide } = cue(old.song, song, this.position(old), hurry)
    const from = ctx.currentTime + wait; const entry = from + glide; const beat = 60 / song.bpm; const matched = speed !== 1
    const length = matched ? 8 * beat * (song.bpm > 120 ? 2 : 1) : 4 * beat; const end = entry + length
    const rate = old.source.playbackRate
    if (matched) { rate.setValueAtTime(1, from); rate.linearRampToValueAtTime(speed, entry) }
    const next = this.play(name, buffer, entry)
    const steps = 32; const up = Float32Array.from({ length: steps }, (_, i) => Math.sin((i / (steps - 1)) * Math.PI / 2)); const down = up.slice().reverse()
    if (matched) {
      next.gain.gain.setValueCurveAtTime(up, entry, length * 0.6)
      next.high.frequency.setValueAtTime(260, entry); next.high.frequency.exponentialRampToValueAtTime(10, entry + length / 2)
      old.high.frequency.setValueAtTime(10, entry); old.high.frequency.exponentialRampToValueAtTime(420, entry + length / 2)
      old.gain.gain.cancelScheduledValues(entry); old.gain.gain.setValueCurveAtTime(down, entry + length * 0.3, length * 0.7)
    } else {
      const last = 60 / old.song.bpm; this.echo.delayTime.setValueAtTime(last * 1.5 > 1.9 ? last : last * 1.5, ctx.currentTime)
      old.echo.gain.setValueAtTime(0, Math.max(ctx.currentTime, entry - 2 * last)); old.echo.gain.linearRampToValueAtTime(0.7, entry); old.echo.gain.setValueAtTime(0, entry + 0.05)
      old.gain.gain.cancelScheduledValues(entry - 0.02); old.gain.gain.setTargetAtTime(0, entry, 0.05)
      next.gain.gain.setValueAtTime(1, entry)
    }
    old.source.stop(end + 0.3); old.source.onended = () => { old.gain.disconnect(); old.echo.disconnect() }
    this.deck = next; this.busyUntil = end + 0.3
  }

  /** Keep the picture on the music: nudge the film's speed when it is close, jump when it is not. */
  private follow(film: HTMLVideoElement, deck: Deck) {
    if (film.paused || film.seeking || film.readyState < 3) return
    const { seconds } = deck.song; const heard = this.position(deck) - (this.ctx.outputLatency || 0)
    if (heard < 0) return
    let off = film.currentTime - (heard % seconds); off -= Math.round(off / seconds) * seconds
    if (Math.abs(off) > 0.3) {
      if (performance.now() < this.seekAfter) return
      this.seekAfter = performance.now() + 1500; film.playbackRate = 1; film.currentTime = (heard + 0.05) % seconds
    } else film.playbackRate = Math.abs(off) < 0.015 ? 1 : clamp(1 - off, 0.9, 1.1)
  }

  private tick = () => {
    this.frame = this.on ? requestAnimationFrame(this.tick) : 0
    const { ctx } = this; const { films, near } = this.look(); const now = ctx.currentTime
    if (!this.on) { this.onBeat(0); for (const f of films) f.el.querySelector('video')!.playbackRate = 1; return }
    const { deck } = this
    if (ctx.state === 'running' && near.name !== deck?.name && now > this.busyUntil && !this.loading) {
      this.loading = true
      this.load(near.name).then((buffer) => { if (this.on) this.change(near.name, buffer, near.open > 0.3) }, (e) => console.warn('No music here', e)).finally(() => { this.loading = false })
    }
    if (!deck) return
    // The last film opens on a spoken line, so its song starts over as the blinds part: nobody should miss it on the way there.
    if (deck.name === 'blinds' && near.name === 'blinds') {
      if (near.open === 0) this.armed = true
      else if (near.open > 0.5 && this.armed) {
        if (this.position(deck) < 4) this.armed = false // the line is still to come, at 4.2 s
        else if (now > this.busyUntil && !this.loading) { this.armed = false; this.change(deck.name, deck.source.buffer!, true); return }
      }
    } else this.armed = true
    // Have the songs on either side ready before they are needed.
    const at = films.findIndex((f) => f.name === deck.name); for (const f of [films[at + 1], films[at - 1]]) if (f) void this.load(f.name).catch(() => {})
    const mine = films[at]; const talking = document.querySelector('dialog[open]') ? 0 : 'speechSynthesis' in window && speechSynthesis.speaking ? 0.25 : 1
    aim(deck.low.frequency, SOFT * (20000 / SOFT) ** mine.open, now, 0.12)
    aim(this.out.gain, (0.6 + 0.4 * mine.open) * talking, now, 0.2)
    if (mine.open > 0 && this.position(deck) > 0) this.follow(mine.el.querySelector('video')!, deck)
    const beats = beatAt(deck.song, Math.max(0, this.position(deck) - (ctx.outputLatency || 0))) / (deck.song.bpm > 120 ? 2 : 1)
    this.onBeat(Math.exp(-5 * (beats % 1)) * (0.5 + 0.5 * mine.open))
  }
}
