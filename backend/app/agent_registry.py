"""Static specialist registry. Agents are planners/reviewers, never command executors."""
AGENTS = [
 {"id":"jarvis-coordinator","name":"Jarvis Coordinator","team":"orchestration","purpose":"Decompose operator requests into bounded, reviewable work proposals.","capabilities":["task_decomposition","specialist_routing","summary"],"execution":False},
 {"id":"red-team-planner","name":"Red Team Planner","team":"red-team","purpose":"Prepare authorized lab assessment plans and scope checklists.","capabilities":["lab_scope_review","assessment_planning"],"execution":False},
 {"id":"blue-team-analyst","name":"Blue Team Analyst","team":"blue-team","purpose":"Review defensive posture and organize detection and response recommendations.","capabilities":["defensive_review","hardening_recommendations"],"execution":False},
 {"id":"purple-team-coordinator","name":"Purple Team Coordinator","team":"purple-team","purpose":"Map approved lab scenarios to defensive validation objectives.","capabilities":["control_mapping","validation_planning"],"execution":False},
 {"id":"dfir-analyst","name":"DFIR Analyst","team":"dfir","purpose":"Structure incident triage, evidence preservation, and timeline plans.","capabilities":["triage_planning","evidence_checklist","timeline_summary"],"execution":False},
 {"id":"osint-researcher","name":"OSINT Researcher","team":"osint","purpose":"Plan lawful open-source research with source provenance.","capabilities":["source_planning","provenance_checklist"],"execution":False},
 {"id":"devsecops-reviewer","name":"DevSecOps Reviewer","team":"devsecops","purpose":"Review repository and pipeline security practices.","capabilities":["configuration_review","dependency_review"],"execution":False}
]
AGENT_BY_ID = {agent["id"]: agent for agent in AGENTS}
