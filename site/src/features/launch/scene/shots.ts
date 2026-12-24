/** One camera position per chapter. Each belongs to the element with the matching data-shot, and scrolling blends between them.
 *  at: point looked at (mm). turn: degrees around it, 0 is the front. It keeps counting past 360, so the camera never swings back. up: degrees above. far: distance (mm).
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
  hero: { turn: 18, up: 14, far: 430, y: 0.05 },
  sees: { at: [90, -1, -12], turn: 30, up: 7, far: 128, x: 0.2, dark: 1, lean: 7 },
  shows: { at: [42, 0, -34], turn: 158, up: 40, far: 300, x: -0.22, dark: 1, xray: 1, beam: 1, lean: 6 },
  speaks: { at: [74, -4, -112], turn: 284, up: 8, far: 140, x: 0.27, dark: 1, rings: 1, lean: 6 },
  apart: { at: [0, 0, -100], turn: 392, up: 30, far: 1080, x: 0.07, y: 0.09, apart: 1, lean: 3 },
  together: { at: [0, 0, -70], turn: 698, up: 20, far: 560, x: 0.1, y: -0.06, lean: 10 },
  contact: { at: [0, 0, -20], turn: 745, up: 26, far: 430, y: -0.2, fold: 1, dark: 1, lean: 18 },
}
/** Upright windows: words go below the picture, so it sits higher and further away. */
export const UPRIGHT: Record<string, Partial<Shot>> = {
  hero: { far: 1060, x: -0.02, y: -0.14 }, sees: { far: 300, x: 0, y: -0.14 }, shows: { far: 440, x: 0, y: -0.14 }, speaks: { far: 400, x: 0, y: -0.14 },
  apart: { far: 2450, x: -0.06, y: 0.04 }, together: { far: 1250, x: 0 }, contact: { far: 1080, y: -0.2 },
}
export const shot = (id: string, upright: boolean): Shot => ({ ...base, ...SHOTS[id], ...(upright ? UPRIGHT[id] : {}) })
