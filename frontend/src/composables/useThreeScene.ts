import { ref, onMounted, onUnmounted, type Ref } from 'vue'
import {
  Scene,
  PerspectiveCamera,
  WebGLRenderer,
  Color,
  type Camera,
  type WebGLRenderer as WebGLRendererType,
} from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

export interface ThreeSceneContext {
  container: Ref<HTMLCanvasElement | null>
  scene: Scene
  camera: Camera
  renderer: WebGLRendererType
  controls: OrbitControls
  animate: () => void
  addAnimationCallback: (cb: () => void) => () => void
}

/**
 * 自封装 Three.js 场景 composable。
 * 管理 场景/相机/渲染器/OrbitControls/动画循环/resize/dispose 生命周期。
 */
export function useThreeScene(bgColor = 0x0d1117): ThreeSceneContext {
  const container = ref<HTMLCanvasElement | null>(null)

  const scene = new Scene()
  scene.background = new Color(bgColor)

  const camera = new PerspectiveCamera(45, 1, 0.1, 1000)
  camera.position.set(30, 25, 35)

  const renderer = new WebGLRenderer({ antialias: true, alpha: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  // canvas 以 CSS 100% 填满容器，drawing buffer 由 setSize(w,h,false) 按 DPR 设定。
  // 否则高分屏(DPR=2)下 canvas 会以设备像素尺寸显示并溢出容器，吸引子跑出视口。
  renderer.domElement.style.display = 'block'
  renderer.domElement.style.width = '100%'
  renderer.domElement.style.height = '100%'

  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.target.set(0, 0, 15)

  let animId = 0
  let mounted = false
  const animationCallbacks: Array<() => void> = []

  function resize() {
    if (!container.value) return
    const { width, height } = container.value.getBoundingClientRect()
    renderer.setSize(width, height, false)
    const cam = camera as PerspectiveCamera
    cam.aspect = width / Math.max(height, 1)
    cam.updateProjectionMatrix()
  }

  function addAnimationCallback(cb: () => void) {
    animationCallbacks.push(cb)
    return () => {
      const idx = animationCallbacks.indexOf(cb)
      if (idx > -1) animationCallbacks.splice(idx, 1)
    }
  }

  function animate() {
    if (!mounted) return
    animId = requestAnimationFrame(animate)
    // 执行所有注册的动画回调
    for (const cb of animationCallbacks) {
      cb()
    }
    controls.update()
    renderer.render(scene, camera)
  }

  onMounted(() => {
    if (container.value) {
      container.value.appendChild(renderer.domElement)
      resize()
      mounted = true
      animate()
      window.addEventListener('resize', resize)
    }
  })

  onUnmounted(() => {
    mounted = false
    cancelAnimationFrame(animId)
    window.removeEventListener('resize', resize)
    controls.dispose()
    renderer.dispose()
  })

  return { container, scene, camera, renderer, controls, animate, addAnimationCallback }
}
