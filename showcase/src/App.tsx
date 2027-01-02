import {
  Component,
  Suspense,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ComponentRef,
  type ErrorInfo,
  type ReactNode,
} from 'react'
import { Canvas, useFrame, useThree, type RootState } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import type { Group, Mesh } from 'three'

const INITIAL_CAMERA_POSITION: readonly [number, number, number] = [3.9, 2.7, 5.2]
const INITIAL_CAMERA_TARGET: readonly [number, number, number] = [0, 1.2, 0]

function getPrefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false
  }
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function detectWebGLSupport(): boolean {
  if (typeof document === 'undefined') {
    return false
  }
  try {
    const probeCanvas = document.createElement('canvas')
    const gl =
      probeCanvas.getContext('webgl2', { failIfMajorPerformanceCaveat: false }) ??
      probeCanvas.getContext('webgl', { failIfMajorPerformanceCaveat: false })
    if (!gl) {
      return false
    }
    const loseExt = gl.getExtension('WEBGL_lose_context')
    loseExt?.loseContext()
    return true
  } catch {
    return false
  }
}

interface ErrorBoundaryProps {
  children: ReactNode
  onReset: () => void
}

interface ErrorBoundaryState {
  hasError: boolean
  message: string
}

class SceneErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, message: '' }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error.message || 'An unexpected rendering error occurred.',
    }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    void error
    void info
  }

  private handleReset = (): void => {
    this.setState({ hasError: false, message: '' })
    this.props.onReset()
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div className="fallback-overlay">
          <div className="fallback-card fallback-card--error" role="alert">
            <h2 className="fallback-title">3D scene failed to load</h2>
            <p className="fallback-text">{this.state.message}</p>
            <button type="button" className="control-btn" onClick={this.handleReset}>
              Retry 3D scene
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}

interface BeaconSceneProps {
  paused: boolean
  wireframe: boolean
  resetSignal: number
}

function BeaconScene({ paused, wireframe, resetSignal }: BeaconSceneProps) {
  const coreRef = useRef<Mesh>(null)
  const ringARef = useRef<Mesh>(null)
  const ringBRef = useRef<Mesh>(null)
  const sculptureRef = useRef<Group>(null)
  const controlsRef = useRef<ComponentRef<typeof OrbitControls>>(null)
  const camera = useThree((state) => state.camera)
  const viewportAspect = useThree((state) => state.size.width / Math.max(1, state.size.height))

  const getResponsiveCameraPosition = useCallback((): [number, number, number] => {
    const scale = viewportAspect < 0.75 ? 1.45 : viewportAspect < 1 ? 1.18 : 1
    return [
      INITIAL_CAMERA_POSITION[0] * scale,
      INITIAL_CAMERA_POSITION[1] * scale,
      INITIAL_CAMERA_POSITION[2] * scale,
    ]
  }, [viewportAspect])

  const appliedInitialRef = useRef(false)
  const lastResetRef = useRef(0)
  useEffect(() => {
    if (appliedInitialRef.current && resetSignal === lastResetRef.current) {
      return
    }
    appliedInitialRef.current = true
    lastResetRef.current = resetSignal
    const [x, y, z] = getResponsiveCameraPosition()
    camera.position.set(x, y, z)
    const controls = controlsRef.current
    if (controls) {
      controls.target.set(
        INITIAL_CAMERA_TARGET[0],
        INITIAL_CAMERA_TARGET[1],
        INITIAL_CAMERA_TARGET[2],
      )
      controls.update()
    } else {
      camera.lookAt(
        INITIAL_CAMERA_TARGET[0],
        INITIAL_CAMERA_TARGET[1],
        INITIAL_CAMERA_TARGET[2],
      )
    }
  }, [camera, getResponsiveCameraPosition, resetSignal])

  useFrame((_, rawDelta) => {
    if (paused) {
      return
    }
    const delta = Math.min(rawDelta, 0.1)
    if (coreRef.current) {
      coreRef.current.rotation.y += delta * 0.45
      coreRef.current.rotation.x += delta * 0.16
    }
    if (ringARef.current) {
      ringARef.current.rotation.z += delta * 0.28
    }
    if (ringBRef.current) {
      ringBRef.current.rotation.x -= delta * 0.22
      ringBRef.current.rotation.y += delta * 0.14
    }
    if (sculptureRef.current) {
      sculptureRef.current.rotation.y += delta * 0.06
    }
  })

  return (
    <>
      <color attach="background" args={['#0e1520']} />
      <fog attach="fog" args={['#0e1520', 9, 22]} />

      <hemisphereLight args={['#b8d3f2', '#26344b', 1.1]} />
      <directionalLight
        position={[4.5, 6.5, 3.5]}
        intensity={2.2}
        color="#f8fbff"
        castShadow
        shadow-mapSize={[1024, 1024]}
        shadow-camera-near={1}
        shadow-camera-far={18}
        shadow-camera-left={-3.5}
        shadow-camera-right={3.5}
        shadow-camera-top={3.5}
        shadow-camera-bottom={-3.5}
        shadow-bias={-0.0004}
      />
      <directionalLight position={[-4, 3, -3.5]} intensity={0.7} color="#38bdf8" />

      <group ref={sculptureRef} position={[0, 1.58, 0]}>
        <mesh ref={coreRef} castShadow>
          <octahedronGeometry args={[0.58, 0]} />
          <meshStandardMaterial
            color="#2dd4bf"
            metalness={0.35}
            roughness={0.28}
            wireframe={wireframe}
          />
        </mesh>

        <mesh ref={ringARef} rotation={[Math.PI / 3, 0, 0]} castShadow>
          <torusGeometry args={[0.92, 0.032, 16, 64]} />
          <meshStandardMaterial
            color="#cbd5e1"
            metalness={0.7}
            roughness={0.25}
            wireframe={wireframe}
          />
        </mesh>

        <mesh ref={ringBRef} rotation={[0, Math.PI / 5, Math.PI / 2.6]} castShadow>
          <torusGeometry args={[1.18, 0.022, 16, 72]} />
          <meshStandardMaterial
            color="#38bdf8"
            metalness={0.55}
            roughness={0.32}
            wireframe={wireframe}
          />
        </mesh>
      </group>

      <mesh position={[0, 0.14, 0]} castShadow receiveShadow>
        <cylinderGeometry args={[0.82, 0.96, 0.28, 48]} />
        <meshStandardMaterial
          color="#1e293b"
          metalness={0.25}
          roughness={0.62}
          wireframe={wireframe}
        />
      </mesh>

      <mesh rotation-x={-Math.PI / 2} position={[0, 0, 0]} receiveShadow>
        <circleGeometry args={[9, 64]} />
        <meshStandardMaterial color="#111a28" roughness={0.92} metalness={0.05} />
      </mesh>

      <OrbitControls
        ref={controlsRef}
        makeDefault
        enableDamping
        dampingFactor={0.08}
        target={[INITIAL_CAMERA_TARGET[0], INITIAL_CAMERA_TARGET[1], INITIAL_CAMERA_TARGET[2]]}
        minDistance={2.8}
        maxDistance={14}
        maxPolarAngle={Math.PI / 2 - 0.05}
      />
    </>
  )
}

interface CanvasViewportProps {
  paused: boolean
  wireframe: boolean
  resetSignal: number
  onReady: () => void
  onContextLost: () => void
  onContextRestored: () => void
  onRendererMount: () => void
  onRendererUnmount: () => void
}

function CanvasViewport({
  paused,
  wireframe,
  resetSignal,
  onReady,
  onContextLost,
  onContextRestored,
  onRendererMount,
  onRendererUnmount,
}: CanvasViewportProps) {
  const cleanupRef = useRef<(() => void) | null>(null)
  const mountedRendererRef = useRef(false)

  useEffect(() => {
    return () => {
      cleanupRef.current?.()
      cleanupRef.current = null
      if (mountedRendererRef.current) {
        mountedRendererRef.current = false
        onRendererUnmount()
      }
    }
  }, [onRendererUnmount])

  const handleCreated = useCallback(
    (state: RootState) => {
      cleanupRef.current?.()

      const canvas = state.gl.domElement
      const handleLost = (event: Event) => {
        event.preventDefault()
        onContextLost()
      }
      const handleRestored = () => {
        onContextRestored()
      }

      canvas.addEventListener('webglcontextlost', handleLost, false)
      canvas.addEventListener('webglcontextrestored', handleRestored, false)

      cleanupRef.current = () => {
        canvas.removeEventListener('webglcontextlost', handleLost, false)
        canvas.removeEventListener('webglcontextrestored', handleRestored, false)
      }

      if (!mountedRendererRef.current) {
        mountedRendererRef.current = true
        onRendererMount()
      }

      onReady()
    },
    [onContextLost, onContextRestored, onReady, onRendererMount],
  )

  return (
    <Canvas
      role="img"
      aria-label="Interactive 3D geometric beacon scene"
      shadows="percentage"
      dpr={[1, 2]}
      camera={{
        position: [INITIAL_CAMERA_POSITION[0], INITIAL_CAMERA_POSITION[1], INITIAL_CAMERA_POSITION[2]],
        fov: 42,
        near: 0.1,
        far: 60,
      }}
      gl={{ antialias: true, powerPreference: 'high-performance' }}
      onCreated={handleCreated}
    >
      <Suspense fallback={null}>
        <BeaconScene paused={paused} wireframe={wireframe} resetSignal={resetSignal} />
      </Suspense>
    </Canvas>
  )
}

export default function App() {
  const webglSupported = useMemo(() => detectWebGLSupport(), [])
  const [sceneMounted, setSceneMounted] = useState(true)
  const [sceneReady, setSceneReady] = useState(false)
  const [contextLost, setContextLost] = useState(false)
  const [paused, setPaused] = useState<boolean>(() => getPrefersReducedMotion())
  const [wireframe, setWireframe] = useState(false)
  const [resetSignal, setResetSignal] = useState(0)
  const [rendererCount, setRendererCount] = useState(0)
  const [sceneInstanceKey, setSceneInstanceKey] = useState(0)
  const [announcement, setAnnouncement] = useState('')

  const handleReady = useCallback(() => {
    setSceneReady(true)
  }, [])

  const handleContextLost = useCallback(() => {
    setContextLost(true)
    setAnnouncement('WebGL context lost. Waiting to restore or retry.')
  }, [])

  const handleContextRestored = useCallback(() => {
    setContextLost(false)
    setAnnouncement('WebGL context restored.')
  }, [])

  const handleRendererMount = useCallback(() => {
    setRendererCount((count) => count + 1)
  }, [])

  const handleRendererUnmount = useCallback(() => {
    setRendererCount((count) => Math.max(0, count - 1))
  }, [])

  const handleRetryScene = useCallback(() => {
    setContextLost(false)
    setSceneReady(false)
    setSceneMounted(true)
    setSceneInstanceKey((key) => key + 1)
    setAnnouncement('Retrying 3D scene.')
  }, [])

  const handleTogglePaused = useCallback(() => {
    setPaused((prev) => {
      const next = !prev
      setAnnouncement(next ? 'Motion paused.' : 'Motion resumed.')
      return next
    })
  }, [])

  const handleToggleWireframe = useCallback(() => {
    setWireframe((prev) => {
      const next = !prev
      setAnnouncement(next ? 'Wireframe mode enabled.' : 'Shaded mode enabled.')
      return next
    })
  }, [])

  const handleResetView = useCallback(() => {
    setResetSignal((signal) => signal + 1)
    setAnnouncement('Camera view reset.')
  }, [])

  const handleToggleScene = useCallback(() => {
    setSceneMounted((prev) => {
      const next = !prev
      if (!next) {
        setSceneReady(false)
        setContextLost(false)
        setAnnouncement('3D scene hidden and unloaded.')
      } else {
        setSceneReady(false)
        setContextLost(false)
        setSceneInstanceKey((key) => key + 1)
        setAnnouncement('3D scene loading.')
      }
      return next
    })
  }, [])

  const showCanvas = webglSupported && sceneMounted && !contextLost
  const controlsActive = showCanvas && sceneReady

  return (
    <div
      className="showcase-shell"
      data-renderer-count={rendererCount}
      data-scene-ready={sceneReady ? 'true' : 'false'}
      data-scene-mounted={sceneMounted ? 'true' : 'false'}
      data-webgl-supported={webglSupported ? 'true' : 'false'}
    >
      <header className="showcase-header">
        <div className="brand-card">
          <h1 className="brand-title">CogniCore Showcase Shell</h1>
          <p className="brand-subtitle">
            Isolated typed React Three Fiber foundation (no backend or simulated intelligence)
          </p>
        </div>
        <div className="scope-badge" aria-label="Operating mode">
          Offline shell
        </div>
      </header>

      <main className="scene-layer" aria-label="3D showcase viewport">
        {!webglSupported ? (
          <div className="fallback-overlay">
            <div className="fallback-card fallback-card--error" role="alert">
              <h2 className="fallback-title">WebGL is unavailable</h2>
              <p className="fallback-text">
                This browser or device does not expose a WebGL context required to render the 3D
                showcase scene. Overlay controls remain accessible below.
              </p>
            </div>
          </div>
        ) : !sceneMounted ? (
          <div className="fallback-overlay">
            <div className="fallback-card" role="status">
              <h2 className="fallback-title">3D scene unloaded</h2>
              <p className="fallback-text">
                The WebGL canvas has been unmounted to release rendering resources.
              </p>
              <button type="button" className="control-btn" onClick={handleToggleScene}>
                Show 3D scene
              </button>
            </div>
          </div>
        ) : contextLost ? (
          <div className="fallback-overlay">
            <div className="fallback-card fallback-card--error" role="alert">
              <h2 className="fallback-title">WebGL context lost</h2>
              <p className="fallback-text">
                The browser interrupted the 3D graphics context. You can retry mounting the scene.
              </p>
              <button type="button" className="control-btn" onClick={handleRetryScene}>
                Retry 3D scene
              </button>
            </div>
          </div>
        ) : (
          <SceneErrorBoundary onReset={handleRetryScene}>
            {!sceneReady && (
              <div className="loading-banner" role="status" aria-live="polite">
                Loading 3D scene…
              </div>
            )}
            <CanvasViewport
              key={sceneInstanceKey}
              paused={paused}
              wireframe={wireframe}
              resetSignal={resetSignal}
              onReady={handleReady}
              onContextLost={handleContextLost}
              onContextRestored={handleContextRestored}
              onRendererMount={handleRendererMount}
              onRendererUnmount={handleRendererUnmount}
            />
          </SceneErrorBoundary>
        )}
      </main>

      <aside className="control-panel" aria-label="Showcase controls">
        <div className="control-row">
          <button
            type="button"
            className="control-btn"
            aria-pressed={paused}
            disabled={!controlsActive}
            onClick={handleTogglePaused}
          >
            {paused ? 'Resume motion' : 'Pause motion'}
          </button>
          <button
            type="button"
            className="control-btn"
            aria-pressed={wireframe}
            disabled={!controlsActive}
            onClick={handleToggleWireframe}
          >
            {wireframe ? 'Shaded view' : 'Wireframe'}
          </button>
          <button
            type="button"
            className="control-btn"
            disabled={!controlsActive}
            onClick={handleResetView}
          >
            Reset view
          </button>
          <button
            type="button"
            className="control-btn"
            aria-pressed={!sceneMounted}
            disabled={!webglSupported}
            onClick={handleToggleScene}
          >
            {sceneMounted ? 'Hide 3D scene' : 'Show 3D scene'}
          </button>
        </div>
        <p className="control-hint">Drag to orbit · Scroll to zoom · Tab to navigate controls</p>
      </aside>

      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {announcement}
      </div>
    </div>
  )
}
