# Spatial Mission Control

## Purpose

Spatial Mission Control adds an interactive 3D viewport to the Jarvis Cyber Operations user-space companion. It is a visualization and navigation surface layered into the React application; it does not replace Kodachi's native desktop dashboard or change the host operating system.

## Rendering architecture

- **React + TypeScript + Vite:** application shell and build.
- **Three.js + React Three Fiber:** declarative scene graph and WebGL renderer.
- **Drei:** orbit controls and instanced repeated scene geometry.
- **@react-three/uikit:** spatial HUD text and panel rendered inside the scene.
- **DOM overlays:** accessible navigation, host status, inventory, forms, and evidence panels remain outside the canvas.
- **Zustand:** selected spatial layer shared between DOM controls and scene components.
- **TanStack Query:** local API caching, refresh invalidation, and 30-second polling.
- **Tailwind CSS / shadcn-style primitives:** utility styling and reusable DOM controls.

## Scene composition

The current scene contains an orbital operations core, two rings, eight illustrative node markers, and a reference grid. Core, Red, Blue, and DFIR layer selection changes the scene accent and the in-scene HUD label. Drei OrbitControls provide orbit and zoom interaction.

The current node positions are static visual placeholders. They are not derived from host inventory, network discovery, attack paths, or telemetry. Do not use the scene as evidence of a real network or security event.

## Performance choices

- `frameloop="demand"` for a mostly static scene.
- Device-pixel ratio capped to `[1, 1.75]`.
- Instanced rendering for repeated node markers.
- Orbit controls invalidate the render when interaction changes the view.
- Development profiling dependency `r3f-perf`.
- WebGL fallback text when a rendering context cannot be created.

## Data flow

Host compatibility and tool inventory remain sourced from the existing loopback FastAPI read-only endpoints. TanStack Query caches and polls those endpoints every 30 seconds and supports explicit refresh. The current release does not implement WebSocket/SSE telemetry, live topology ingestion, or high-frequency state streaming.

## Security and compatibility

- The canvas is not a command terminal and exposes no host execution action.
- Agent orchestration remains proposal/approval only.
- Lab runtime lifecycle methods remain disabled.
- No direct Kodachi system-file modifications or native dashboard embedding.
- Browser WebGL availability and target-hardware performance require physical Kodachi 10 validation.


## Phase 4B — Passive topology telemetry foundation

The viewport now consumes `GET /api/v1/topology/snapshot`. The backend reads local interface names and operational states from sysfs and detects whether an active default route exists from procfs. It emits a normalized, timestamped topology snapshot with a deterministic SHA-256 snapshot identifier, node/edge relationships, and explicit collection flags.

The 3D scene now places observed interface and default-route nodes from that snapshot instead of rendering the previous fixed set of eight placeholder nodes. The frontend polls the snapshot every 10 seconds through TanStack Query and refreshes it on the explicit host refresh action.

**Privacy and scope:** gateway IPs, assigned IPs, MAC addresses, packet contents, remote hosts, and DNS names are not collected. There is no active probing, scanning, packet capture, or network configuration change. This is local host-interface topology, not a LAN map, attack-path graph, or remote asset inventory.

**Limitations:** this is a point-in-time snapshot, not an event stream. There is no durable telemetry history, WebSocket/SSE channel, remote agent, multi-host aggregation, or alert correlation. The current frontend layer selector remains a visual filter theme and does not yet filter actual red/blue/DFIR event categories.
