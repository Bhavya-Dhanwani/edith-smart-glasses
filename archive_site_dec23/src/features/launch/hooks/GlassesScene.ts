import * as THREE from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z)
const smooth = (a: number, b: number, v: number) => THREE.MathUtils.smoothstep(v, a, b)

/** How far (mm) each part travels when the glasses come apart. L is the wearer's left, +x. */
const OFFSETS: Record<string, THREE.Vector3> = {
  front_face: V(0, 0, 105),
  lenses: V(0, 0, 52),
  optics: V(0, 58, 0),
  glass_L: V(0, -52, -10),
  glass_R: V(0, -52, -10),
  temple_L: V(105, 0, -45),
  boards_L: V(62, 0, -45),
  camera_L: V(62, 0, 0),
  plate_L: V(12, 0, -45),
  pod_cover_L: V(12, -48, -70),
  camera_cover: V(105, -48, -45),
  temple_R: V(-105, 0, -45),
  boards_R: V(-62, 0, -45),
  plate_R: V(-12, 0, -45),
  pod_cover_R: V(-12, -48, -70),
}

type Mode = 'wear' | 'explode'
export interface FrameInfo {
  /** Projects a model-space point to canvas pixels. */
  project: (p: THREE.Vector3) => { x: number; y: number }
  lens: { x: number; y: number }[]
  part: (name: string) => { x: number; y: number }
}

/** Owns one WebGL view of the glasses. Scroll sets `progress`; dragging spins the model. */
export class GlassesScene {
  progress = 0
  onFrame?: (info: FrameInfo) => void
  private renderer: THREE.WebGLRenderer
  private scene = new THREE.Scene()
  private camera = new THREE.PerspectiveCamera(30, 1, 1, 4000)
  private shell = new THREE.MeshStandardMaterial({ color: 0x1b1b1e, roughness: 0.5 })
  private model = new THREE.Group()
  /** Outline of the left lens; the wearer view is clipped to it. */
  private lens: THREE.Vector3[] = []
  private eye = V(32, 0, -30)
  private parts = new Map<string, { node: THREE.Object3D; home: THREE.Vector3; centre: THREE.Vector3 }>()
  private spin = { x: 0, y: 0, tx: 0, ty: 0 }
  private eased = 0
  private glance = { x: 0, y: 0, tx: 0, ty: 0 }
  private lift = new Map<string, number>()
  /** Part being pointed at in the exploded view; it drifts a little further out. */
  focus: string | null = null
  private drag: { x: number; y: number } | null = null
  private cleanup: (() => void)[] = []
  private canvas: HTMLCanvasElement
  private mode: Mode
  private still: boolean

  constructor(canvas: HTMLCanvasElement, mode: Mode, still: boolean) {
    this.canvas = canvas
    this.mode = mode
    this.still = still
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true })
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75))
    const pmrem = new THREE.PMREMGenerator(this.renderer)
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
    this.scene.environmentIntensity = 0.55
    pmrem.dispose()
    const key = new THREE.DirectionalLight(0xffffff, 2.4)
    key.position.set(-300, 400, 300)
    this.scene.add(key, this.model)

    const resize = new ResizeObserver(() => this.resize())
    resize.observe(canvas)
    const seen = new IntersectionObserver(([e]) => this.renderer.setAnimationLoop(e.isIntersecting ? () => this.frame() : null))
    seen.observe(canvas)
    this.cleanup.push(() => resize.disconnect(), () => seen.disconnect())
    this.listen()
  }

  async load() {
    const { scene } = await new GLTFLoader().loadAsync('/models/edith.glb')
    const shell = this.shell
    const lens = new THREE.MeshPhysicalMaterial({ color: 0x24262a, roughness: 0.06, transparent: true, opacity: 0.72, side: THREE.DoubleSide, depthWrite: false })
    const glass = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, transparent: true, opacity: 0.5, depthWrite: false })
    const camera = new THREE.MeshStandardMaterial({ color: 0x08080a, roughness: 0.15 })
    const boards = new THREE.MeshStandardMaterial({ color: 0x8b8b92, roughness: 0.5 })
    this.model.add(scene)
    scene.updateMatrixWorld(true)
    scene.traverse((o) => {
      const material = o.name.startsWith('lenses') ? lens : o.name.startsWith('glass') ? glass : /^(boards|optics)/.test(o.name) ? boards : o.name === 'camera_L' ? camera : shell
      if (o instanceof THREE.Mesh) o.material = material
    })
    this.measureLens(scene.getObjectByName('lenses') as THREE.Mesh)
    for (const node of scene.children) {
      const centre = new THREE.Box3().setFromObject(node).getCenter(V(0, 0, 0))
      this.parts.set(node.name, { node, home: node.position.clone(), centre })
    }
  }

  /** Outermost point of the left lens in each direction gives its outline, whatever shape it is. */
  private measureLens(mesh: THREE.Mesh) {
    const at = mesh.geometry.getAttribute('position')
    const points = Array.from({ length: at.count }, (_, i) => V(0, 0, 0).fromBufferAttribute(at, i).applyMatrix4(mesh.matrixWorld)).filter((p) => p.x > 0)
    const centre = new THREE.Box3().setFromPoints(points).getCenter(V(0, 0, 0))
    this.eye.set(centre.x, centre.y, centre.z - 30)
    this.lens = Array.from({ length: 48 }, (_, i) => {
      const dir = V(Math.cos((i / 24) * Math.PI), Math.sin((i / 24) * Math.PI), 0)
      const far = points.reduce((a, b) => (b.dot(dir) > a.dot(dir) ? b : a))
      return V(far.x, far.y, centre.z).sub(centre).multiplyScalar(0.93).add(centre)
    })
  }

  /** A black frame disappears on a dark page, so the dark theme lifts it to graphite. */
  setTheme(dark: boolean) {
    this.shell.color.set(dark ? 0x4a4a50 : 0x1b1b1e)
    this.scene.environmentIntensity = dark ? 0.8 : 0.55
  }

  dispose() {
    this.renderer.setAnimationLoop(null)
    this.cleanup.forEach((fn) => fn())
    this.renderer.dispose()
  }

  private listen() {
    const down = (e: PointerEvent) => { this.drag = { x: e.clientX, y: e.clientY } }
    const move = (e: PointerEvent) => {
      if (e.pointerType === 'mouse' && !this.still) {
        this.glance.ty = (e.clientX / innerWidth - 0.5) * 0.34
        this.glance.tx = (e.clientY / innerHeight - 0.5) * 0.16
      }
      if (this.drag) {
        this.spin.ty += (e.clientX - this.drag.x) * 0.008
        this.spin.tx = THREE.MathUtils.clamp(this.spin.tx + (e.clientY - this.drag.y) * 0.004, -0.5, 0.5)
        this.drag = { x: e.clientX, y: e.clientY }
      }
    }
    const up = () => { this.drag = null }
    this.canvas.addEventListener('pointerdown', down)
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', up)
    window.addEventListener('pointercancel', up)
    this.cleanup.push(() => {
      this.canvas.removeEventListener('pointerdown', down)
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', up)
      window.removeEventListener('pointercancel', up)
    })
  }

  private resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas
    if (!w || !h) return
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
  }

  private frame() {
    const k = this.still ? 1 : 0.12
    this.eased += (this.progress - this.eased) * k
    this.spin.x += (this.spin.tx - this.spin.x) * k
    this.spin.y += (this.spin.ty - this.spin.y) * k
    this.glance.x += (this.glance.tx - this.glance.x) * 0.06
    this.glance.y += (this.glance.ty - this.glance.y) * 0.06
    if (this.mode === 'wear') this.wear(this.eased)
    else this.explode(this.eased)
    this.camera.updateMatrixWorld()
    this.model.updateMatrixWorld()
    this.renderer.render(this.scene, this.camera)

    const project = (p: THREE.Vector3) => {
      const v = p.clone().applyMatrix4(this.model.matrixWorld).project(this.camera)
      return { x: ((v.x + 1) / 2) * this.canvas.clientWidth, y: ((1 - v.y) / 2) * this.canvas.clientHeight }
    }
    this.onFrame?.({
      project,
      lens: this.lens.map(project),
      part: (name) => {
        const p = this.parts.get(name)
        return project(p ? p.centre.clone().add(p.node.position).sub(p.home) : V(0, 0, 0))
      },
    })
  }

  /** Orbit from the front to behind the wearer's head, then push forward into one lens. */
  private wear(p: number) {
    const fit = Math.max(1, 1.35 / this.camera.aspect)
    const orbit = smooth(0, 0.55, p)
    const push = smooth(0.4, 0.9, p)
    const free = 1 - smooth(0.05, 0.4, p)
    const angle = 0.55 - orbit * (Math.PI + 0.55)
    const radius = 430 * fit
    const outside = V(Math.sin(angle) * radius, 120 - orbit * 60, -45 + Math.cos(angle) * radius)
    this.camera.position.lerpVectors(outside, this.eye, push)
    this.camera.lookAt(V(0, -22 * (1 - orbit), -45).lerp(V(this.eye.x, this.eye.y, 60), push))
    this.model.rotation.set((this.spin.x + this.glance.x) * free, (this.spin.y + this.glance.y) * free, 0)
  }

  private explode(p: number) {
    const fit = Math.max(1, 1.2 / this.camera.aspect)
    const open = smooth(0.08, 0.7, p)
    for (const [name, part] of this.parts) {
      const offset = OFFSETS[name]
      if (!offset) continue
      const lift = this.lift.get(name) ?? 0
      const next = lift + ((this.focus === name ? 0.4 : 0) - lift) * 0.14
      this.lift.set(name, next)
      part.node.position.copy(part.home).addScaledVector(offset, open * (1 + next))
    }
    const angle = 0.75 - p * 0.35
    this.camera.position.set(Math.sin(angle) * 690 * fit, 250 * fit, -45 + Math.cos(angle) * 690 * fit)
    this.camera.lookAt(this.camera.aspect > 1.2 ? -35 : 30, 0, -45)
    this.model.rotation.set(this.spin.x + this.glance.x, this.spin.y + this.glance.y, 0)
  }
}
