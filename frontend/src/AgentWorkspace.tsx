import { FormEvent, useEffect, useState } from "react";
import { Bot, CheckCircle2, Clock3, FilePlus2, ShieldAlert } from "lucide-react";

const API = "http://127.0.0.1:8765";
type Agent = { id: string; name: string; team: string; purpose: string; execution: boolean };
type Task = { id: string; proposal: { agent_id: string; kind: string; title: string; objective: string; scope: string; constraints: string[] }; proposal_sha256: string; status: string; created_at: string; execution_enabled: boolean };

export default function AgentWorkspace() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [agentId, setAgentId] = useState("blue-team-analyst");
  const [kind, setKind] = useState("defensive_review");
  const [title, setTitle] = useState("Review local defensive posture");
  const [objective, setObjective] = useState("Prepare a prioritized defensive review checklist using read-only host observations.");
  const [scope, setScope] = useState("local-readonly");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const [a, t] = await Promise.all([fetch(`${API}/api/v1/agents`), fetch(`${API}/api/v1/tasks`)]);
      if (!a.ok || !t.ok) throw new Error("API unavailable");
      const agentData = await a.json() as { agents: Agent[] };
      const taskData = await t.json() as { tasks: Task[] };
      setAgents(agentData.agents); setTasks(taskData.tasks);
    } catch { setMessage("Connect the local FastAPI service to load agent roles and task history."); }
  }
  useEffect(() => { void load(); }, []);

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/tasks`, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agent_id: agentId, kind, title, objective, scope, constraints: ["Plan only", "No host commands or tool execution"] }) });
      const data = await response.json() as { detail?: string; id?: string };
      if (!response.ok) throw new Error(data.detail ?? "Could not create proposal");
      setMessage(`Proposal ${data.id} created. It is pending review and cannot execute.`);
      await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Request failed"); }
    finally { setBusy(false); }
  }

  async function approve(task: Task) {
    setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/api/v1/tasks/${task.id}/approve`, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ proposal_sha256: task.proposal_sha256, operator_confirmation: "I_APPROVE_THIS_PLAN" }) });
      const data = await response.json() as { detail?: string; message?: string };
      if (!response.ok) throw new Error(data.detail ?? "Approval failed");
      setMessage(data.message ?? "Plan approval recorded."); await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Approval failed"); }
    finally { setBusy(false); }
  }

  return <div className="agent-workspace">
    <div className="section-intro"><span className="eyebrow">PLAN-ONLY ORCHESTRATION / v0.2.0</span><h2>Specialist agents</h2>
      <p>Role contracts and reviewable task proposals. No LLM is connected and no agent can execute commands.</p></div>
    {message && <div className="notice" role="status"><ShieldAlert size={16}/>{message}</div>}
    <div className="agent-cards">{agents.map(agent => <article className="panel agent-card" key={agent.id}>
      <div className="agent-icon"><Bot size={18}/></div><div><h3>{agent.name}</h3><small>{agent.team.toUpperCase()} · {agent.id}</small><p>{agent.purpose}</p><b className="unknown">EXECUTION DISABLED</b></div>
    </article>)}</div>
    <div className="agent-columns">
      <section className="panel">
        <div className="panel-head"><div><span className="eyebrow">TASK DESIGNER</span><h3>New task proposal</h3></div><FilePlus2 size={18}/></div>
        <form className="proposal-form" onSubmit={submit}>
          <label>Specialist<select value={agentId} onChange={e => setAgentId(e.target.value)}>{agents.map(a => <option value={a.id} key={a.id}>{a.name}</option>)}</select></label>
          <label>Task type<select value={kind} onChange={e => setKind(e.target.value)}>
            <option value="defensive_review">Defensive review</option><option value="inventory_review">Inventory review</option>
            <option value="lab_assessment_plan">Lab assessment plan</option><option value="incident_triage_plan">Incident triage plan</option>
            <option value="osint_research_plan">OSINT research plan</option><option value="devsecops_review">DevSecOps review</option>
          </select></label>
          <label>Title<input value={title} onChange={e => setTitle(e.target.value)} minLength={4} maxLength={120} required/></label>
          <label>Objective<textarea value={objective} onChange={e => setObjective(e.target.value)} minLength={12} maxLength={1200} rows={3} required/></label>
          <label>Scope<input value={scope} onChange={e => setScope(e.target.value)} placeholder="local-readonly or lab:training-range" required/></label>
          <button className="refresh submit-proposal" disabled={busy} type="submit">{busy ? "Submitting…" : "Create plan proposal"}</button>
        </form>
        <p className="muted-note">Lab scope labels are not validated or provisioned lab environments. Use only a lab you own or are authorized to test.</p>
      </section>
      <section className="panel">
        <div className="panel-head"><div><span className="eyebrow">OPERATOR REVIEW</span><h3>Task queue</h3></div><Clock3 size={18}/></div>
        <div className="task-list">{tasks.length === 0 && <p className="muted-note">No proposals yet. Create one to begin the review workflow.</p>}
          {tasks.map(task => <article className="task-card" key={task.id}>
            <div className="task-heading"><b>{task.proposal.title}</b><span className={task.status === "pending_approval" ? "unknown" : "ok"}>{task.status.replaceAll("_"," ").toUpperCase()}</span></div>
            <p>{task.proposal.objective}</p><small>{task.proposal.agent_id} · {task.proposal.scope}</small>
            <div className="digest">SHA-256 · {task.proposal_sha256}</div>
            {task.status === "pending_approval" && <button className="approve-button" disabled={busy} onClick={() => void approve(task)}><CheckCircle2 size={14}/> Approve plan only</button>}
            <div className="non-exec">Execution: disabled</div>
          </article>)}
        </div>
      </section>
    </div>
  </div>;
}
