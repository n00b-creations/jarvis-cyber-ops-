import { useEffect, useState } from "react";
import { CheckCircle2, FlaskConical, LockKeyhole, Plus, RefreshCw, ShieldAlert, Trash2 } from "lucide-react";

const API = "http://127.0.0.1:8765";
type AdapterManifest = { adapter_id: string; runtime: string; adapter_version: string; enabled: false; inspection_only: true; lifecycle_status: "disabled"; network_isolation: "unverified"; rootless_enforcement: "unverified"; resource_limit_enforcement: "unverified"; cleanup_verification: "unavailable" };
type Preflight = { overall_status: "ready" | "blocked" | "unknown"; checks: { id: string; status: "pass" | "fail" | "unknown"; detail: string }[]; limitations: string[] };
type Lab = {
  id: string;
  status: string;
  proposal_sha256: string;
  proposal: { name: string; profile_id: string; purpose: string; cpu_limit: number; memory_mb: number; disk_gb: number; ttl_minutes: number; assigned_agents: string[] };
};

export default function LabWorkspace() {
  const [labs, setLabs] = useState<Lab[]>([]);
  const [name, setName] = useState("Blue Team Training");
  const [profile, setProfile] = useState("podman-rootless");
  const [purpose, setPurpose] = useState("defensive_training");
  const [objective, setObjective] = useState("Create a disposable defensive training environment for local practice.");
  const [authorization, setAuthorization] = useState("Operator confirms this is a personally controlled training environment.");
  const [agents, setAgents] = useState(["blue-team-analyst", "dfir-analyst"]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [preflight, setPreflight] = useState<Preflight | null>(null);
  const [preflightBusy, setPreflightBusy] = useState(false);
  const [adapterManifest, setAdapterManifest] = useState<AdapterManifest | null>(null);

  async function refresh() {
    try {
      const response = await fetch(`${API}/api/v1/labs`);
      if (!response.ok) throw new Error("Unable to load lab inventory");
      const data = await response.json() as { labs: Lab[] };
      setLabs(data.labs ?? []);
    } catch {
      setMessage("Local API unavailable. Start the backend on 127.0.0.1:8765.");
    }
  }

  async function refreshAdapterManifest() {
    try {
      const response = await fetch(`${API}/api/v1/labs/runtime/adapter`);
      if (!response.ok) throw new Error("Adapter manifest unavailable");
      setAdapterManifest(await response.json() as AdapterManifest);
    } catch {
      setAdapterManifest(null);
    }
  }

  useEffect(() => { void refresh(); void refreshAdapterManifest(); }, []);

  async function runPreflight() {
    setPreflightBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/labs/runtime/preflight`);
      if (!response.ok) throw new Error("Isolation preflight request failed");
      const data = await response.json() as Preflight;
      setPreflight(data);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to run isolation preflight");
    } finally { setPreflightBusy(false); }
  }

  async function createPlan() {
    setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/labs`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name, profile_id: profile, purpose, objective, authorization_basis: authorization,
          assigned_agents: agents, cpu_limit: 2, memory_mb: 2048, disk_gb: 10,
          ttl_minutes: 60, network_policy: "deny_all"
        })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Lab plan rejected");
      setMessage(`Plan created: ${data.id}. Approval is plan-only; no runtime was started.`);
      await refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Lab plan failed");
    } finally { setBusy(false); }
  }

  async function approve(lab: Lab) {
    setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/labs/${lab.id}/approve`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ proposal_sha256: lab.proposal_sha256, operator_confirmation: "I_APPROVE_THIS_LAB_PLAN" })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Approval failed");
      setMessage(data.message);
      await refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Approval failed");
    } finally { setBusy(false); }
  }

  async function cleanup(lab: Lab) {
    setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/labs/${lab.id}/cleanup`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ operator_confirmation: "I_REQUEST_LAB_CLEANUP_PLAN" })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Cleanup plan failed");
      setMessage(data.message);
      await refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Cleanup plan failed");
    } finally { setBusy(false); }
  }

  function toggleAgent(agent: string) {
    setAgents(current => current.includes(agent) ? current.filter(item => item !== agent) : [...current, agent]);
  }

  return <section className="lab-workspace">
    <div className="lab-banner">
      <div className="lab-banner-icon"><FlaskConical size={23}/></div>
      <div><span className="eyebrow">ISOLATED LAB CONTROL PLANE</span><h2>Build a safe range. <em>Keep the host out.</em></h2>
        <p>Policy, inventory, approval and evidence manifests. Runtime adapters are deliberately disabled in this release.</p></div>
      <span className="lab-lock"><LockKeyhole size={14}/> NO HOST EXECUTION</span>
    </div>
    {message && <div className="lab-message" role="status">{message}</div>}
    <article className="panel lab-adapter-manifest">
      <div className="panel-head"><div><span className="eyebrow">RUNTIME ADAPTER CONTRACT</span><h3>Podman adapter status</h3></div><span className="lab-adapter-disabled">LIFECYCLE DISABLED</span></div>
      {adapterManifest ? <>
        <div className="lab-adapter-facts"><span>Adapter: <b>{adapterManifest.adapter_id}</b></span><span>Version: <b>{adapterManifest.adapter_version}</b></span><span>Runtime: <b>{adapterManifest.runtime}</b></span></div>
        <div className="lab-preflight-grid">
          {[
            ["Network isolation", adapterManifest.network_isolation],
            ["Rootless enforcement", adapterManifest.rootless_enforcement],
            ["Resource enforcement", adapterManifest.resource_limit_enforcement],
            ["Cleanup verification", adapterManifest.cleanup_verification],
          ].map(([label, status]) => <div className="lab-adapter-check" key={label}><b>{label}</b><span>{status.toUpperCase()}</span></div>)}
        </div>
      </> : <p className="muted-note">Adapter manifest unavailable. Runtime remains disabled.</p>}
      <p className="muted-note">The adapter validates a future specification only. It does not invoke Podman, create containers, or enforce these controls.</p>
    </article>
    <article className="panel lab-preflight">
      <div className="panel-head">
        <div><span className="eyebrow">HOST ISOLATION OBSERVATIONS</span><h3>Runtime preflight</h3></div>
        <button className="refresh" disabled={preflightBusy} onClick={() => void runPreflight()}><RefreshCw size={14}/>{preflightBusy ? "Inspecting…" : "Run read-only checks"}</button>
      </div>
      <p className="muted-note">Checks inspect the current process and host only. They do not validate a newly created container or enable runtime execution.</p>
      {preflight && <>
        <div className={`lab-preflight-status ${preflight.overall_status}`}>{preflight.overall_status.toUpperCase()} · PRELIMINARY SIGNAL ONLY</div>
        <div className="lab-preflight-grid">{preflight.checks.map(check =>
          <div className="lab-preflight-check" key={check.id}>
            <span className={`lab-check-state ${check.status}`}>{check.status.toUpperCase()}</span>
            <div><b>{check.id.replaceAll("_", " ")}</b><small>{check.detail}</small></div>
          </div>
        )}</div>
        <ul className="lab-preflight-limitations">{preflight.limitations.map(item => <li key={item}>{item}</li>)}</ul>
      </>}
    </article>
    <div className="lab-columns">
      <article className="panel lab-form">
        <div className="panel-head"><div><span className="eyebrow">NEW ENVIRONMENT</span><h3>Draft lab profile</h3></div><Plus size={18}/></div>
        <label>Lab name<input value={name} onChange={e => setName(e.target.value)} maxLength={64}/></label>
        <label>Runtime profile<select value={profile} onChange={e => setProfile(e.target.value)}>
          <option value="podman-rootless">Rootless Podman (planned)</option>
          <option value="disposable-vm">Disposable VM (planned)</option>
        </select></label>
        <label>Purpose<select value={purpose} onChange={e => setPurpose(e.target.value)}>
          <option value="defensive_training">Defensive training</option>
          <option value="authorized_assessment">Authorized assessment</option>
          <option value="static_malware_analysis">Static malware analysis</option>
          <option value="incident_reproduction">Incident reproduction</option>
        </select></label>
        <label>Objective<textarea value={objective} onChange={e => setObjective(e.target.value)} rows={3}/></label>
        <label>Authorization basis<textarea value={authorization} onChange={e => setAuthorization(e.target.value)} rows={2}/></label>
        <div className="lab-agent-select"><span>Assigned specialist roles</span>
          {["red-team-planner","blue-team-analyst","purple-team-coordinator","dfir-analyst","devsecops-reviewer"].map(agent =>
            <label className="lab-check" key={agent}><input type="checkbox" checked={agents.includes(agent)} onChange={() => toggleAgent(agent)}/>{agent}</label>
          )}
        </div>
        <div className="lab-policy">
          <b><ShieldAlert size={14}/> Required policy contract · not runtime-enforced</b>
          <span>Network: deny all · CPU: 2 · RAM: 2 GiB · Disk: 10 GiB · TTL: 60 min</span>
          <span>No host networking, mounts, devices, port forwards, capabilities or privileged mode.</span>
        </div>
        <button className="lab-primary" disabled={busy || name.trim().length < 3 || objective.trim().length < 20 || authorization.trim().length < 20} onClick={() => void createPlan()}>
          {busy ? "Working…" : "Create approval plan"}
        </button>
      </article>
      <article className="panel lab-inventory">
        <div className="panel-head"><div><span className="eyebrow">LIFECYCLE INVENTORY</span><h3>Lab plans</h3></div><button className="refresh" onClick={() => void refresh()}><RefreshCw size={14}/> Refresh</button></div>
        {labs.length === 0 && <p className="muted-note">No lab plans yet. Create a profile to establish an approval and audit record.</p>}
        {labs.map(lab => <div className="lab-card" key={lab.id}>
          <div className="lab-card-head"><div><b>{lab.proposal.name}</b><small>{lab.proposal.profile_id} · {lab.proposal.purpose.replaceAll("_", " ")}</small></div><span className={lab.status === "approved_plan_only" ? "tag" : "tag neutral"}>{lab.status.replaceAll("_", " ").toUpperCase()}</span></div>
          <div className="lab-facts"><span>{lab.proposal.cpu_limit} CPU</span><span>{lab.proposal.memory_mb} MiB RAM</span><span>{lab.proposal.disk_gb} GiB disk</span><span>{lab.proposal.ttl_minutes} min TTL</span></div>
          <small className="lab-assignees">Agents: {lab.proposal.assigned_agents.join(", ") || "None assigned"}</small>
          <div className="lab-actions">
            {lab.status === "pending_approval" && <button disabled={busy} onClick={() => void approve(lab)}><CheckCircle2 size={14}/> Approve exact plan</button>}
            {lab.status === "approved_plan_only" && <button disabled={busy} onClick={() => void cleanup(lab)}><Trash2 size={14}/> Record cleanup plan</button>}
            <span>Runtime: disabled</span>
          </div>
        </div>)}
      </article>
    </div>
    <p className="lab-disclaimer">Approval does not start a container or VM. Cleanup records intent only. Evidence registration stores metadata and hashes, not artifact bytes.</p>
  </section>;
}
