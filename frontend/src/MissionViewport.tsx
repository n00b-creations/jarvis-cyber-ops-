import { Canvas } from "@react-three/fiber";
import { Instances, Instance, OrbitControls } from "@react-three/drei";
import { Container, Text } from "@react-three/uikit";
import { Suspense } from "react";
import { Perf } from "r3f-perf";
import { create } from "zustand";

type Layer = "CORE" | "RED" | "BLUE" | "DFIR";
type MissionState = { activeLayer: Layer; setActiveLayer: (layer: Layer) => void };
export const useMissionStore = create<MissionState>((set) => ({
  activeLayer: "CORE",
  setActiveLayer: (activeLayer) => set({ activeLayer }),
}));

const nodePositions: [number, number, number][] = [
  [-2.8, 0.2, 0.3], [-2.1, 1.15, -0.4], [-1.4, -0.8, 0.8],
  [1.7, 1.15, -0.5], [2.6, -0.3, 0.2], [1.1, -1.1, -0.8],
  [0.1, 1.8, 0.2], [-0.2, -1.8, 0.4],
];

function OperationsCore() {
  const activeLayer = useMissionStore((state) => state.activeLayer);
  const accent = activeLayer === "RED" ? "#ff6a7a" : activeLayer === "BLUE" ? "#55b9ff" : activeLayer === "DFIR" ? "#c19aff" : "#55e2d0";

  return (
    <>
      <ambientLight intensity={0.7} />
      <pointLight position={[4, 5, 5]} intensity={22} color="#55e2d0" />
      <pointLight position={[-5, -2, -4]} intensity={12} color="#3679c9" />
      <mesh>
        <sphereGeometry args={[1.28, 48, 48]} />
        <meshStandardMaterial color="#0a2637" metalness={0.7} roughness={0.28} wireframe />
      </mesh>
      <mesh rotation={[Math.PI / 2.7, 0.2, 0]}>
        <torusGeometry args={[1.72, 0.012, 8, 128]} />
        <meshBasicMaterial color={accent} transparent opacity={0.8} />
      </mesh>
      <mesh rotation={[0.8, 0.5, 0.3]}>
        <torusGeometry args={[2.02, 0.006, 8, 128]} />
        <meshBasicMaterial color="#2c7894" transparent opacity={0.55} />
      </mesh>
      <Instances limit={nodePositions.length} range={nodePositions.length}>
        <sphereGeometry args={[0.075, 16, 16]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={1.6} />
        {nodePositions.map((position, index) => (
          <Instance key={index} position={position} scale={index === 6 ? 1.35 : 1} />
        ))}
      </Instances>
      <gridHelper args={[18, 36, "#174b5a", "#102b3a"]} position={[0, -2.25, 0]} />
      <group position={[-3.8, 2.25, 0]}>
      <Container
        sizeX={2.6}
        sizeY={0.78}
        padding={10}
        gap={5}
        backgroundColor="#061827"
        borderColor="#277f83"
        borderWidth={1}
        flexDirection="column"
      >
        <Text fontSize={10} color="#66dccc" fontWeight="bold">JARVIS / SPATIAL HUD</Text>
        <Text fontSize={13} color="#e4f4fa">OPS LAYER · {activeLayer}</Text>
        <Text fontSize={9} color="#86a9bb">LOCAL · APPROVAL-GATED</Text>
      </Container>
      </group>
    </>
  );
}

type Props = { hostConnected: boolean; installedTools: number; totalTools: number };

export default function MissionViewport({ hostConnected, installedTools, totalTools }: Props) {
  const activeLayer = useMissionStore((state) => state.activeLayer);
  const setActiveLayer = useMissionStore((state) => state.setActiveLayer);
  const layers: Layer[] = ["CORE", "RED", "BLUE", "DFIR"];

  return (
    <section className="mission-viewport" aria-label="Interactive 3D operations viewport">
      <Canvas
        camera={{ position: [0, 1.1, 7.7], fov: 42 }}
        dpr={[1, 1.75]}
        frameloop="demand"
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
        fallback={<div className="webgl-fallback">3D rendering is unavailable. Use the operational panels below.</div>}
      >
        <Suspense fallback={null}>
          {import.meta.env.DEV && <Perf position="top-left" minimal />}
          <OperationsCore />
          <OrbitControls enableDamping dampingFactor={0.08} enablePan={false} minDistance={5.5} maxDistance={10} />
        </Suspense>
      </Canvas>

      <div className="mission-overlay mission-overlay-top">
        <div className="mission-title"><span className="eyebrow">SPATIAL OPERATIONS ENVIRONMENT</span><h2>Mission <em>Control</em></h2><p>Interactive topology viewport · user-space companion</p></div>
        <div className="mission-health"><span className={hostConnected ? "health-dot" : "health-dot offline"} />{hostConnected ? "LOCAL API CONNECTED" : "HOST LINK STANDBY"}<small>EXECUTION ENGINES DISABLED</small></div>
      </div>

      <div className="mission-overlay mission-overlay-bottom">
        <div className="mission-layer-switch" aria-label="Operations layer">
          {layers.map((layer) => (
            <button key={layer} type="button" aria-pressed={activeLayer === layer} className={activeLayer === layer ? "layer-button selected" : "layer-button"} onClick={() => setActiveLayer(layer)}>{layer}</button>
          ))}
        </div>
        <div className="mission-readout"><span>TOOL INVENTORY <b>{installedTools}/{totalTools || "—"}</b></span><span>AGENT MODE <b>PLAN ONLY</b></span><span>LAB MODE <b>ISOLATED / DISABLED</b></span></div>
      </div>
      <div className="mission-hint">DRAG TO ORBIT · SCROLL TO ZOOM</div>
    </section>
  );
}
