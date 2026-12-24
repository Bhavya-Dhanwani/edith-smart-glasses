import * as THREE from 'three'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import model from '../../../assets/edith.glb?url'
import { FRAME, PARTS } from './parts'
import { shot, type Shot } from './shots'

const { clamp, degToRad, lerp, smoothstep } = THREE.MathUtils
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z)
/** Share of the closing scroll that one part takes to get home. */
const WINDOW = 0.2

/** A dark room with bright panels. Their reflections are what make the black plastic readable. */
function studio() {
  const room = new THREE.Scene()
  room.add(new THREE.Mesh(new THREE.BoxGeometry(20, 20, 20), new THREE.MeshBasicMaterial({ color: 0x1b1b1d, side: THREE.BackSide })))
  const panel = (x: number, y: number, z: number, w: number, h: number, power: number) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color().setScalar(power), side: THREE.DoubleSide }))
    m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m)
  }
  panel(0, 9, 1, 12, 5, 7); panel(-9, 2, 4, 3, 12, 6); panel(9, 3, -3, 2, 12, 9); panel(4, 1, 9, 5, 2, 2.5); panel(0, -9, 0, 14, 8, 0.9); panel(-5, 4, -9, 6, 3, 6)
  return room
}

interface Moving { node: THREE.Object3D; home: THREE.Vector3; out: THREE.Vector3; from: number; counted: boolean; lift: number; away: number; spot: THREE.Vector3; name: string; note: string }
export interface Hooks {
  onPart: (part: { name: string; note: string } | null) => void
  onCount: (placed: number) => void
}

/** The glasses behind the whole page. Scrolling picks the shot, the pointer leans and lights them, dragging turns them. */
export class GlassesScene {
  /** 0 to 1: how loud the speaker rings are. */
  loud = 0
  private hum = { loud: 0, phase: 0 }
  private renderer: THREE.WebGLRenderer
  private scene = new THREE.Scene()
  private camera = new THREE.PerspectiveCamera(26, 1, 10, 6000)
  private glasses = new THREE.Group()
  private lamp = new THREE.DirectionalLight(0xffffff, 1.6)
  private shell = new THREE.MeshPhysicalMaterial({ color: 0x1a1a1c, roughness: 0.46, clearcoat: 0.25, clearcoatRoughness: 0.5 })
  private parts: Moving[] = []
  private hinges: Partial<Record<'L' | 'R', THREE.Object3D>> = {}
  private beam = new THREE.Group()
  private rings: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>[] = []
  private now: Shot = { ...shot('hero', false), apart: 0.5 }
  private pointer = { x: 0, y: 0, ex: 0, ey: 0, inside: false }
  private spin = { x: 0, y: 0, vx: 0, vy: 0, drag: null as { x: number; y: number } | null }
  private pointed: Moving | 'frame' | null = null
  private seen = 0
  private placed = -1
  private clock = new THREE.Timer()
  private ray = new THREE.Raycaster()
  private stops: (() => void)[] = []
  private anchors: HTMLElement[]
  private canvas: HTMLCanvasElement
  private hooks: Hooks
  private still = matchMedia('(prefers-reduced-motion: reduce)').matches

  constructor(canvas: HTMLCanvasElement, hooks: Hooks) {
    this.canvas = canvas
    this.hooks = hooks
    this.anchors = [...document.querySelectorAll<HTMLElement>('[data-shot]')]
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true })
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75))
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping
    const pmrem = new THREE.PMREMGenerator(this.renderer)
    this.scene.environment = pmrem.fromScene(studio(), 0.02).texture
    pmrem.dispose()
    this.scene.add(this.glasses, this.lamp)
    this.makeBeam()
    this.listen()
  }

  async load() {
    const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(model)
    this.glasses.add(scene)
    const clear = (opacity: number) => new THREE.MeshPhysicalMaterial({ color: 0xdfe9f5, roughness: 0.04, transparent: true, opacity, depthWrite: false })
    const glass: Record<string, THREE.Material> = { optic: clear(0.1), mirror: clear(0.32), glass: clear(0.22) }
    const eye = new THREE.MeshPhysicalMaterial({ color: 0x05060a, roughness: 0.06, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 2 })
    scene.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return
      const name = (o.material as THREE.Material).name.split('.')[0]
      if (name === 'film shell') o.material = this.shell
      else if (glass[name]) o.material = glass[name]
    })
    const find = new Map<string, THREE.Object3D>()
    scene.traverse((o) => { if (o.userData.name ?? o.name) find.set((o.userData.name as string) ?? o.name, o) })
    this.hinges = { L: find.get('Hinge L'), R: find.get('Hinge R') }
    this.parts = PARTS.map((p, i) => {
      const node = find.get(p.id) ?? find.get(THREE.PropertyBinding.sanitizeNodeName(p.id))
      if (!node) throw new Error(`The model has no part called ${p.id}`)
      return { node, home: node.position.clone(), out: V(...p.out), from: (1 - WINDOW) * (1 - i / (PARTS.length - 1)), counted: !p.id.startsWith('Wires'), lift: 0, away: 0, spot: V(), name: p.name, note: p.note }
    })
    this.hinges.L?.add(...this.rings)
    // The camera's own glass is a flat disc in the model. A curved one catches the lights as you move.
    const lens = new THREE.Group(); lens.position.set(94.2, -1.3, -24)
    const dome = new THREE.Mesh(new THREE.SphereGeometry(16, 48, 24, 0, Math.PI * 2, 0, 0.5), eye); dome.rotation.x = Math.PI / 2; lens.add(dome)
    for (const r of [6.6, 4.4, 2.6]) { const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 0.16, 8, 64), new THREE.MeshStandardMaterial({ color: 0x55585e, metalness: 1, roughness: 0.25 })); ring.position.z = Math.sqrt(256 - r * r); lens.add(ring) }
    this.glasses.updateMatrixWorld(true); this.glasses.add(lens); const cam = this.parts.find((p) => p.name === 'Camera')!.node
    cam.traverse((o) => { if (o instanceof THREE.Mesh && o.material === glass.glass) o.visible = false }); cam.attach(lens)
    this.resize()
    this.renderer.setAnimationLoop(() => this.frame())
  }

  /** The light from both screens: out through the magnifier, off the angled glass, into the eye. */
  private makeBeam() {
    const c = document.createElement('canvas'); c.width = 8; c.height = 64
    const g = c.getContext('2d')!; const f = g.createLinearGradient(0, 0, 0, 64)
    f.addColorStop(0, '#2a3a4a'); f.addColorStop(0.5, '#fff'); f.addColorStop(1, '#2a3a4a'); g.fillStyle = f; g.fillRect(0, 0, 8, 64)
    const map = new THREE.CanvasTexture(c); map.wrapS = map.wrapT = THREE.RepeatWrapping
    for (const s of [-1, 1]) {
      const run = [V(s * 78, 1.3, -15.7), V(s * 32.5, 1.3, -15.7), V(s * 32.5, 1.3, -92)]
      for (let i = 0; i < 2; i++) {
        const [a, b] = [run[i], run[i + 1]]; const long = a.distanceTo(b)
        const m = new THREE.MeshBasicMaterial({ map: map.clone(), color: 0xbfe2ff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, side: THREE.DoubleSide })
        m.map!.repeat.set(1, long / 22)
        const tube = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, long, 20, 1, true), m)
        tube.position.copy(a).lerp(b, 0.5); tube.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize()); this.beam.add(tube)
      }
    }
    this.glasses.add(this.beam)
    for (let i = 0; i < 5; i++) {
      const r = new THREE.Mesh(new THREE.TorusGeometry(1, 0.012, 6, 72), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthWrite: false }))
      r.rotation.y = Math.PI / 2; this.rings.push(r)
    }
  }

  private listen() {
    const on = <K extends keyof WindowEventMap>(type: K, fn: (e: WindowEventMap[K]) => void) => {
      addEventListener(type, fn, { passive: true }); this.stops.push(() => removeEventListener(type, fn))
    }
    on('resize', () => this.resize())
    on('pointermove', (e) => {
      this.pointer.x = (e.clientX / innerWidth) * 2 - 1; this.pointer.y = (e.clientY / innerHeight) * 2 - 1; this.pointer.inside = true
      const d = this.spin.drag
      if (!d) return
      this.spin.vy = (e.clientX - d.x) * 0.45; this.spin.vx = e.pointerType === 'mouse' ? (e.clientY - d.y) * 0.3 : 0
      this.spin.y += this.spin.vy; this.spin.x = clamp(this.spin.x + this.spin.vx, -70, 70); d.x = e.clientX; d.y = e.clientY
    })
    on('pointerdown', (e) => {
      if (e.button || (e.target as Element).closest('a, button, dialog, [data-solid]')) return
      this.pointer.x = (e.clientX / innerWidth) * 2 - 1; this.pointer.y = (e.clientY / innerHeight) * 2 - 1; this.pointer.inside = true
      this.spin.drag = { x: e.clientX, y: e.clientY }; document.documentElement.dataset.drag = ''
    })
    const drop = () => { this.spin.drag = null; delete document.documentElement.dataset.drag }
    on('pointerup', drop); on('pointercancel', drop); on('blur', drop)
  }

  private resize() {
    const [w, h] = [this.canvas.clientWidth, this.canvas.clientHeight]
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix()
  }

  /** The shot for this scroll position. Between two chapters the first and last fifth hold still, so words can be read. */
  private target(): Shot {
    const mid = innerHeight / 2; const upright = innerWidth / innerHeight < 0.9
    const at = this.anchors.map((a) => { const r = a.getBoundingClientRect(); return r.top + r.height / 2 })
    let i = at.findLastIndex((y) => y <= mid)
    if (i < 0) i = 0
    const a = shot(this.anchors[i].dataset.shot!, upright)
    if (i === at.length - 1) return a
    const b = shot(this.anchors[i + 1].dataset.shot!, upright)
    const raw = clamp((mid - at[i]) / (at[i + 1] - at[i]), 0, 1); const k = smoothstep(raw, 0.14, 0.86)
    const out = { ...a }
    for (const key of Object.keys(a) as (keyof Shot)[]) if (key !== 'at') out[key] = lerp(a[key], b[key], k)
    out.at = a.at.map((v, n) => lerp(v, b.at[n], k)) as Shot['at']
    if (a.apart !== b.apart) out.apart = lerp(a.apart, b.apart, clamp((raw - 0.06) / 0.86, 0, 1))
    return out
  }

  private frame() {
    if (this.covered()) return
    this.clock.update()
    const dt = Math.min(this.clock.getDelta(), 0.05); const t = this.clock.getElapsed()
    const follow = this.still ? 1 : 1 - Math.exp(-dt * 7); const goal = this.target(); const n = this.now
    for (const key of Object.keys(n) as (keyof Shot)[]) if (key !== 'at') n[key] = lerp(n[key], goal[key], follow)
    n.at = n.at.map((v, i) => lerp(v, goal.at[i], follow)) as Shot['at']
    document.documentElement.style.setProperty('--dark', String(smoothstep(n.dark, 0.35, 0.65)))

    // pointer and drag
    const p = this.pointer; const s = this.spin; const soft = 1 - Math.exp(-dt * 5)
    p.ex += ((this.still ? 0 : p.x) - p.ex) * soft; p.ey += ((this.still ? 0 : p.y) - p.ey) * soft
    if (!s.drag) { s.y += s.vy *= 0.94; s.x += s.vx *= 0.94; const back = 1 - Math.exp(-dt * 1.4); s.y -= (s.y - Math.round(s.y / 360) * 360) * back; s.x -= s.x * back }
    const idle = this.still ? 0 : Math.sin(t * 0.7) * 1.2
    this.glasses.position.set(...n.at); this.glasses.rotation.set(degToRad(p.ey * n.lean * 0.6 + s.x), degToRad(p.ex * n.lean + s.y + idle), 0)
    this.glasses.children.forEach((c) => c.position.set(-n.at[0], -n.at[1], -n.at[2]))

    // parts
    let placed = 1
    for (const m of this.parts) {
      const k = smoothstep((n.apart - m.from) / WINDOW, 0, 1)
      m.away = k
      m.lift += ((this.pointed === m ? 1 : 0) - m.lift) * soft
      m.node.position.copy(m.home).addScaledVector(m.out, k * (1 + m.lift * 0.22))
      if (m.counted && k < 0.02) placed++
    }
    if (placed !== this.placed) this.hooks.onCount(this.placed = placed)
    this.hinges.L?.rotation.set(0, degToRad(86) * smoothstep(n.fold, 0, 0.7), 0); this.hinges.R?.rotation.set(0, degToRad(-86) * smoothstep(n.fold, 0.3, 1), 0)

    // see-through shell, light path, sound
    const xray = n.xray > 0.01
    if (this.shell.transparent !== xray) { this.shell.transparent = xray; this.shell.depthWrite = !xray; this.shell.needsUpdate = true }
    this.shell.opacity = lerp(1, 0.1, n.xray)
    this.beam.visible = n.beam > 0.02
    for (const b of this.beam.children as THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>[]) { b.material.opacity = n.beam * 0.6; b.material.map!.offset.y = -t * 0.9 }
    const hum = this.hum; hum.loud += (this.loud - hum.loud) * soft; hum.phase += dt * (0.3 + hum.loud * 0.7)
    this.rings.forEach((r, i) => {
      const k = (hum.phase + i / this.rings.length) % 1; const size = 7 + k * (24 + hum.loud * 20)
      r.visible = n.rings > 0.02; r.position.set(-3.5 - k * (26 + hum.loud * 22), -1, -82.9); r.scale.setScalar(size); r.material.opacity = n.rings * (1 - k) * (0.5 + hum.loud * 0.5)
    })

    // camera and light
    const [turn, up] = [degToRad(n.turn), degToRad(n.up)]
    const aspect = this.camera.aspect; const far = n.far * (aspect < 0.9 ? 1 : Math.max(1, 1.55 / aspect))   // squarer windows step back, so nothing is cut off
    this.camera.position.set(n.at[0] + far * Math.sin(turn) * Math.cos(up), n.at[1] + far * Math.sin(up), n.at[2] + far * Math.cos(turn) * Math.cos(up)); this.camera.lookAt(...n.at)
    const [w, h] = [this.canvas.clientWidth, this.canvas.clientHeight]; this.camera.setViewOffset(w, h, -n.x * w, -n.y * h, w, h)
    this.lamp.position.set(p.ex * 420, -p.ey * 300 + 160, 320).applyQuaternion(this.camera.quaternion)
    // On white the shell is near black, so words that flip colour over it stay readable.
    this.scene.environmentIntensity = lerp(0.75 + n.apart, 1.5, n.dark); this.lamp.intensity = lerp(0.8 + n.apart * 1.4, 1.8, n.dark); this.shell.color.setScalar(lerp(0.012, 0.02, n.dark))
    this.point(n.apart > 0.5)
    this.renderer.render(this.scene, this.camera)
  }

  /** Which part is under the pointer. Only while the glasses are apart. */
  private point(active: boolean) {
    let hit: Moving | 'frame' | null = null
    if (active && this.pointer.inside && !this.spin.drag) {
      this.ray.setFromCamera(new THREE.Vector2(this.pointer.x, -this.pointer.y), this.camera)
      // Test where parts rest, not where pointing has moved them. Otherwise a part slips from under the pointer and flickers.
      const raised = this.parts.filter((m) => m.lift > 0.001)
      for (const m of raised) { m.spot.copy(m.node.position); m.node.position.addScaledVector(m.out, -m.lift * 0.22 * m.away); m.node.updateMatrixWorld() }
      const first = this.ray.intersectObject(this.glasses, true).find((h) => h.object.visible && !this.rings.includes(h.object as never) && h.object.parent !== this.beam)
      for (const m of raised) { m.node.position.copy(m.spot); m.node.updateMatrixWorld() }
      for (let o = first?.object ?? null; o; o = o.parent) { const m = this.parts.find((x) => x.node === o); if (m) { hit = m; break } }
      if (first && !hit) hit = 'frame'
    }
    const now = this.clock.getElapsed()
    if (hit) this.seen = now
    else if (active && now - this.seen < 0.18) return   // small gaps, such as between wires, don't drop the part
    if (hit === this.pointed) return
    this.pointed = hit; this.hooks.onPart(hit === 'frame' ? FRAME : hit)
  }

  /** True when a solid section fills the window, so nothing needs drawing. */
  private covered() {
    return [...document.querySelectorAll('[data-solid]')].some((e) => { const r = e.getBoundingClientRect(); return r.top <= 0 && r.bottom >= innerHeight })
  }

  dispose() {
    this.renderer.setAnimationLoop(null); this.stops.forEach((f) => f()); this.renderer.dispose()
  }
}
