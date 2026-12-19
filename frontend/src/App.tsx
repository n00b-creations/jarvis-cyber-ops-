import { lazy, Suspense, useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import AgentWorkspace from "./AgentWorkspace";
import LabWorkspace from "./LabWorkspace";
const MissionViewport = lazy(() => import("./MissionViewport"));
import { Button } from "./components/ui/button";
import {
  Activity, Bot, Bug, Cpu, FileText, Gauge, HardDrive, LayoutDashboard,
  LockKeyhole, Network, RefreshCw, Search, Server, Settings, ShieldCheck, FlaskConical,
  Terminal, Workflow, Wifi, AlertTriangle
} from "lucide-react";

type Host = {
  os?: { pretty_name: string; kernel: string; architecture: string; codename: string };
  compatibility?: Record<string, boolean | string>;
  services?: Record<string, string>;
  inspection_mode?: string;
};
type Tool = { binary: string; purpose: string; installed: boolean; path: string };
type TopologySnapshot = { schema_version: string; snapshot_id: string; generated_at: string; telemetry_status: string; summary: { interface_count: number; default_route_present: boolean }; nodes: { id: string; kind: string; label: string; state: string; default_route?: boolean; loopback?: boolean }[]; edges: { source: string; target: string; kind: string }[] };
const API = "http://127.0.0.1:8765";
const nav = [
  ["Mission Control", LayoutDashboard], ["Red Team", Bug], ["Blue Team", ShieldCheck],
  ["Purple Team", Workflow], ["OSINT", Search], ["DFIR", FileText],
  ["AI Agents", Bot], ["Labs", FlaskConical], ["Integrations", Network], ["Settings", Settings]
] as const;

async function getHost(): Promise<Host> {
  const response = await fetch(`${API}/api/v1/host/compatibility`);
  if (!response.ok) throw new Error("Local API returned an error.");
  return response.json() as Promise<Host>;
}
async function getTopology(): Promise<TopologySnapshot> {\n  const response = await fetch(`${API}/api/v1/topology/snapshot`);\n  if (!response.ok) throw new Error("Topology endpoint returned an error.");\n  return response.json() as Promise<TopologySnapshot>;\n}\nasync function getInventory(): Promise<{ tools: Tool[] }> {
  const response = await fetch(`${API}/api/v1/host/inventory`);
  if (!response.ok) throw new Error("Local API returned an error.");
  return response.json() as Promise<{ tools: Tool[] }>;
}

export default function App() {
  const queryClient = useQueryClient();
  const [active, setActive] = useState("Mission Control");
  const hostQuery = useQuery({ queryKey: ["host", "compatibility"], queryFn: getHost, retry: false, refetchInterval: 30000 });
  const inventoryQuery = useQuery({ queryKey: ["host", "inventory"], queryFn: getInventory, retry: false, refetchInterval: 30000 });\n  const topologyQuery = useQuery({ queryKey: ["topology", "snapshot"], queryFn: getTopology, retry: false, refetchInterval: 10000 });
  const host = hostQuery.data ?? null;
  const tools = inventoryQuery.data?.tools ?? [];
  const busy = hostQuery.isFetching || inventoryQuery.isFetching || topologyQuery.isFetching;
  const error = hostQuery.isError || inventoryQuery.isError ? "Local API unavailable. Start the FastAPI backend on 127.0.0.1:8765." : "";
  const installed = useMemo(() => tools.filter(tool => tool.installed), [tools]);
  const compat = host?.compatibility ?? {};
  const checks = [
    ["Debian family", compat.debian_family],
    ["Debian 13 / Trixie", compat.debian_13_trixie],
    ["Kodachi identity", compat.kodachi_detected],
    ["XFCE session", compat.xfce_detected],
    ["Cairo Dock", compat.cairo_dock_detected]
  ];
  async function refresh() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["host", "compatibility"] }),
      queryClient.invalidateQueries({ queryKey: ["host", "inventory"] }),\n      queryClient.invalidateQueries({ queryKey: ["topology", "snapshot"] })
    ]);
  }

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">J</div><div><b>JARVIS</b><small>CYBER OPERATIONS</small></div></div>
      <div className="nav-label">WORKSPACES</div>
      <nav aria-label="Primary workspaces">
        {nav.map(([label, Icon]) => <button key={label} className={active === label ? "nav-item active" : "nav-item"} onClick={() => setActive(label)}>
          <Icon size={17}/><span>{label}</span>
        </button>)}
      </nav>
      <div className="sidebar-foot"><span className="pulse"/> LOCAL SESSION<br/>FOUNDATION BUILD 0.4.0</div>
    </aside>

    <main className="main">
      <header className="topbar">
        <div><span className="eyebrow">KODACHI LINUX 10 / USER-SPACE COMPANION</span><h1>{active}</h1></div>
        <Button variant="outline" size="sm" onClick={() => void refresh()} disabled={busy}><RefreshCw size={15} className={busy ? "spin" : ""}/>{busy ? "Refreshing" : "Refresh host"}</Button>
      </header>

      {error && <div className="notice" role="alert"><AlertTriangle size={17}/>{error}</div>}

      {active === "AI Agents" ? <AgentWorkspace /> : active === "Labs" ? <LabWorkspace /> : active === "Mission Control" ? <>
        <section className="hero">
          <div><span className="eyebrow">MISSION CONTROL / LOCAL STATUS</span><h2>Clarity across<br/><em>every operation.</em></h2>
            <p>One operational workspace for host visibility, investigation planning, and controlled security workflows. The current build is read-only by design.</p>
            <div className="hero-tags"><span><LockKeyhole size={13}/> Read-only host access</span><span><Wifi size={13}/> Loopback API</span></div>
          </div>
          <div className="hero-orb"><div className="orb-core"><Bot size={43}/></div></div>
        </section>

        <Suspense fallback={<div className="mission-loading">Loading spatial operations viewport…</div>}>
          <MissionViewport hostConnected={Boolean(host)} installedTools={installed.length} totalTools={tools.length} topology={topologyQuery.data ?? null} />
        </Suspense>

        <section className="metrics">
          <article className="metric"><span><Gauge size={14}/> HOST PROFILE</span><strong>{host?.os?.codename ?? "Unknown"}</strong><small>{host?.os?.pretty_name ?? "Waiting for local API"}</small></article>
          <article className="metric"><span><HardDrive size={14}/> ALLOWLISTED TOOLS</span><strong>{installed.length}<small className="inline"> / {tools.length || "—"}</small></strong><small>Installed binaries detected</small></article>
          <article className="metric"><span><Cpu size={14}/> EXECUTION ENGINES</span><strong className="amber">Disabled</strong><small>No host command runner is exposed</small></article>
        </section>

        <section className="grid">
          <article className="panel wide">
            <div className="panel-head"><div><span className="eyebrow">HOST INTEGRATION</span><h3>Compatibility inspection</h3></div><span className="tag">READ ONLY</span></div>
            <div className="host-line"><div><b>{host?.os?.pretty_name ?? "Host not connected"}</b><small>{host?.os ? `${host.os.kernel} · ${host.os.architecture}` : "Waiting for local API"}</small></div><span className="tag neutral">{String(compat.status ?? "unknown").toUpperCase()}</span></div>
            <div className="checks">{checks.map(([label, value]) => <div className="check" key={String(label)}><span>{label}</span><b className={value === true ? "ok" : value === false ? "muted" : "unknown"}>{value === true ? "DETECTED" : value === false ? "NOT DETECTED" : "UNKNOWN"}</b></div>)}</div>
            <p className="muted-note">A candidate result is not proof of full Kodachi compatibility. Validate on the actual Kodachi 10 desktop before enabling integrations.</p>
          </article>

          <article className="panel">
            <div className="panel-head"><div><span className="eyebrow">NATIVE SERVICES</span><h3>Service visibility</h3></div><Server size={18}/></div>
            {Object.entries(host?.services ?? {}).map(([name, state]) => <div className="service" key={name}><span>{name}</span><b className={state === "active" ? "ok" : "unknown"}>{state.toUpperCase()}</b></div>)}
            {!host && <p className="muted-note">Service state appears after the local API connects.</p>}
            <p className="muted-note">Inspection only. No service state is changed.</p>
          </article>

          <article className="panel wide">
            <div className="panel-head"><div><span className="eyebrow">TOOL DISCOVERY</span><h3>Installed security tools</h3></div><Terminal size={18}/></div>
            <div className="tool-grid">{installed.slice(0, 15).map(tool => <div className="tool" key={tool.binary}><span className="tool-dot"/><div><b>{tool.binary}</b><small>{tool.purpose}</small></div></div>)}</div>
            {host && installed.length === 0 && <p className="muted-note">No allowlisted tools detected. This does not mean the host has no security tools.</p>}
            {!host && <p className="muted-note">Tool inventory will appear when the local API connects.</p>}
          </article>

          <article className="panel">
            <div className="panel-head"><div><span className="eyebrow">INTEGRATION STATUS</span><h3>Execution engines</h3></div><Activity size={18}/></div>
            {["Rootless container adapter", "VM laboratory", "AI task orchestration", "Voice interface", "Native Kodachi dashboard tab"].map(item => <div className="service" key={item}><span>{item}</span><b className="unknown">PLANNED / DISABLED</b></div>)}
          </article>
        </section>
      </> : <section className="panel workspace-placeholder">
        <span className="eyebrow">WORKSPACE FOUNDATION</span><h2>{active}</h2>
        <p>This workspace is represented in the navigation, but its dedicated workflow is not yet implemented. Mission Control, AI Agents, and Labs contain the current working interfaces.</p>
        <span className="tag neutral">NO EXECUTION CAPABILITY</span>
      </section>}

      <footer>JARVIS CYBER OPERATIONS · 0.4.0 · THREE.JS OPERATIONS VIEWPORT · EXECUTION DISABLED</footer>
    </main>
  </div>;
}
