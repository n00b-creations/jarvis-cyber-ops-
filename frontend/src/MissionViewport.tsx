import { Canvas } from "@react-three/fiber";
import { Instances, Instance, Line, OrbitControls } from "@react-three/drei";
import { Container, Text } from "@react-three/uikit";
import { Suspense, useMemo } from "react";
import { Perf } from "r3f-perf";
import { create } from "zustand";

type Layer = "CORE" | "RED" | "BLUE" | "DFIR";
type MissionState = { activeLayer: Layer; setActiveLayer: (layer: Layer) => void };
export const useMissionStore = create<MissionState>((set) => ({
  activeLayer: "CORE",
  setActiveLayer: (activeLayer) => set({ activeLayer }),
}));

type TopologyNode = {
  id: string; kind: string; label: string; state: string;
  default_route?: boolean; loopback?: boolean;
};
type TopologySnapshot = {
  snapshot_id: string; generated_at: string; telemetry_status: string;
  summary: { interface_count: number; default_route_present: boolean };
  nodes: TopologyNode[];
  edges: { source: string; target: string; kind: string }[];
};
type PositionedNode = { node: TopologyNode; position: [number, number, number] };

function OperationsCore({ topology }: { topology: TopologySnapshot | null }) {
  const activeLayer = useMissionStore((state) => state.activeLayer);
  const accent = activeLayer === "RED" ? "#ff6a7a" : activeLayer === "BLUE" ? "#55b9ff" : activeLayer === "DFIR" ? "#c19aff" : "#55e2d0";
  const positioned = useMemo<PositionedNode[]>(() => {
    const nodes = topology?.nodes.filter((node) => node.kind !== "host") ?? [];
    return nodes.map((node, index) => {
      const angle = (index / Math.max(nodes.length, 1)) * Math.PI * 2 - Math.PI / 2;
      const radius = node.kind === "route" ? 3.0 : 2.25;
      return { node, position: [Math.cos(angle) * radius, Math.sin(angle) * radius * 0.72, node.kind === "route" ? -0.25 : 0.15] };
    });
  }, [topology?.snapshot_id]);
  const nodePositions = positioned.length ? positioned : [];
  const count = Math.max(nodePositions.length, 1);

  return (
    <>
      <ambientLight intensity={0.7} />
      <pointLight position={[4, 5, 5]} intensity={22} color="#55e2d0" />
      <pointLight position={[-5, -2, -4]} intensity={12} color="#3679c9" />
      <mesh>
        <sphereGeometry args={[1.05, 48, 48]} />
        <meshStandardMaterial color="#0a2637" metalness={0.7} roughness={0.28} wireframe />
      </mesh>
      <mesh rotation={[Math.PI / 2.7, 0.2, 0]}>
        <torusGeometry args={[1.42, 0.012, 8, 128]} />
        <meshBasicMaterial color={accent} transparent opacity={0.8} />
      </mesh>
      <mesh rotation={[0.8, 0.5, 0.3]}>
        <torusGeometry args={[1.72, 0.006, 8, 128]} />
        <meshBasicMaterial color="#2c7894" transparent opacity={0.55} />
      </mesh>
      <Instances limit={count} range={nodePositions.length}>
        <sphereGeometry args={[0.11, 16, 16]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={1.6} />
        {nodePositions.map(({ position }, index) => (
          <Instance key={nodePositions[index].node.id} position={position} scale={nodePositions[index].node.kind === "route" ? 1.25 : 1} />
        ))}
      </Instances>
      {nodePositions.map(({ node, position }) => (
        <Line key={node.id + "-link"} points={[[0, 0, 0], position]} color={node.default_route ? "#e3b66b" : "#347d91"} lineWidth={1} transparent opacity={0.65} />
      ))}
      <gridHelper args={[18, 36, "#174b5a", "#102b3a"]} position={[0, -2.25, 0]} />
      <group position={[-3.8, 2.25, 0]}>
        <Container sizeX={2.6} sizeY={0.78} padding={10} gap={5} backgroundColor="#061827" borderColor="#277f83" borderWidth={1} flexDirection="column">
          <Text fontSize={10} color="#66dccc" fontWeight="bold">JARVIS / SPATIAL HUD</Text>
          <Text fontSize={13} color="#e4f4fa">OPS LAYER · {activeLayer}</Text>
          <Text fontSize={9} color="#86a9bb">PASSIVE · READ ONLY</Text>
        </Container>
      </group>
    </>
  );
}

type Props = {
  hostConnected: boolean;
  installedTools: number;
  totalTools: number;
  topology: TopologySnapshot | null;
};

export default function MissionViewport({ hostConnected, installedTools, totalTools, topology }: Props) {
  const activeLayer = useMissionStore((state) => state.activeLayer);
  const setActiveLayer = useMissionStore((state) => state.setActiveLayer);
  const layers: Layer[] = ["CORE", "RED", "BLUE", "DFIR"];
  const topologyAvailable = topology?.telemetry_status === "available";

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
          <OperationsCore topology={topology} />
          <OrbitControls enableDamping dampingFactor={0.08} enablePan={false} minDistance={5.5} maxDistance={10} />
        </Suspense>
      </Canvas>

      <div className="mission-overlay mission-overlay-top">
        <div className="mission-title"><span className="eyebrow">LIVE LOCAL TOPOLOGY / PASSIVE SNAPSHOT</span><h2>Mission <em>Control</em></h2><p>Kernel interface metadata · no active discovery</p></div>
        <div className="mission-health"><span className={topologyAvailable ? "health-dot" : "health-dot offline"} />{topologyAvailable ? `${topology?.summary.interface_count} INTERFACES OBSERVED` : "TOPOLOGY UNAVAILABLE"}<small>{hostConnected ? "HOST API CONNECTED" : "HOST LINK STANDBY"}</small></div>
      </div>

      <div className="mission-overlay mission-overlay-bottom">
        <div className="mission-layer-switch" aria-label="Operations layer">
          {layers.map((layer) => (
            <button key={layer} type="button" aria-pressed={activeLayer === layer} className={activeLayer === layer ? "layer-button selected" : "layer-button"} onClick={() => setActiveLayer(layer)}>{layer}</button>
          ))}
        </div>
        <div className="mission-readout">
          <span>INTERFACES <b>{topology?.summary.interface_count ?? "—"}</b></span>
          <span>DEFAULT ROUTE <b>{topology?.summary.default_route_present ? "PRESENT" : "UNKNOWN"}</b></span>
          <span>COLLECTION <b>PASSIVE / LOCAL</b></span>
        </div>
      </div>
      <div className="mission-hint">DRAG TO ORBIT · SCROLL TO ZOOM · LOCAL METADATA ONLY</div>
    </section>
  );
}
