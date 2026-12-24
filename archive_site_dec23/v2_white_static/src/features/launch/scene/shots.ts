/** One camera position per chapter. Each belongs to the element with the matching data-shot, and scrolling blends between them.
 *  at: point looked at (mm). turn: degrees around it, 0 is the front. up: degrees above. far: distance (mm).
 *  x, y: moves the picture across the window, as a share of its size. */
export interface Shot {
  at: [number, number, number]; turn: number; up: number; far: number; x: number; y: number
  /** 1 is fully apart. */ apart: number
  /** 1 is arms closed. */ fold: number
  /** 1 is a black page. */ dark: number
  /** 1 makes the shell see-through. */ xray: number
  beam: number; rings: number
  /** Degrees the glasses lean towards the pointer. */ lean: number
}
const base: Shot = { at: [0, 0, -40], turn: 0, up: 8, far: 560, x: 0, y: 0, apart: 0, fold: 0, dark: 0, xray: 0, beam: 0, rings: 0, lean: 14 }

export const SHOTS: Record<string, Partial<Shot>> = {
  hero: { turn: 20, up: 13, far: 520, y: 0.02 },
  sees: { at: [90, -1, -12], turn: 26, up: 8, far: 175, x: 0.17, dark: 1, lean: 7 },
  shows: { at: [42, 0, -34], turn: 158, up: 40, far: 250, x: -0.16, dark: 1, xray: 1, beam: 1, lean: 6 },
  speaks: { at: [74, -4, -112], turn: -62, up: 10, far: 250, x: 0.15, dark: 1, rings: 1, lean: 6 },
  apart: { at: [0, 0, -100], turn: 32, up: 30, far: 1080, apart: 1, lean: 10 },
  together: { at: [0, 0, -70], turn: 338, up: 20, far: 640, lean: 10 },
  contact: { at: [0, 0, -20], turn: 0, up: 16, far: 560, y: -0.2, fold: 1, dark: 1, lean: 18 },
}
/** Upright windows: words go below the picture, so it sits higher and further away. */
export const UPRIGHT: Record<string, Partial<Shot>> = {
  hero: { far: 900, y: -0.2 }, sees: { far: 300, x: 0, y: -0.14 }, shows: { far: 440, x: 0, y: -0.14 }, speaks: { far: 400, x: 0, y: -0.14 },
  apart: { far: 2100, y: 0.02 }, together: { far: 1150 }, contact: { far: 950, y: -0.2 },
}
export const shot = (id: string, upright: boolean): Shot => ({ ...base, ...SHOTS[id], ...(upright ? UPRIGHT[id] : {}) })
