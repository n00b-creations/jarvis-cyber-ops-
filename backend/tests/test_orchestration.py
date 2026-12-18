import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from app.orchestration import ApprovalRequest,TaskProposal,create_task,approve_task,list_tasks,audit_for_task,validate_proposal
class OrchestrationTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.patch=patch("app.orchestration.DB_PATH",Path(self.temp.name)/"state"/"test.db"); self.patch.start()
 def tearDown(self): self.patch.stop(); self.temp.cleanup()
 def proposal(self):
  return TaskProposal(agent_id="red-team-planner",kind="lab_assessment_plan",title="Review isolated training lab",objective="Prepare a bounded assessment checklist for the disposable training lab.",scope="lab:training-range",constraints=["No production targets","Plan only"])
 def test_create_is_pending_and_non_executable(self):
  task=create_task(self.proposal()); self.assertEqual(task["status"],"pending_approval"); self.assertFalse(task["execution_enabled"]); self.assertEqual(len(list_tasks()),1)
 def test_approval_is_digest_bound_and_plan_only(self):
  task=create_task(self.proposal()); bad=ApprovalRequest(proposal_sha256="0"*64,operator_confirmation="I_APPROVE_THIS_PLAN")
  with self.assertRaisesRegex(ValueError,"does not match"): approve_task(task["id"],bad)
  good=ApprovalRequest(proposal_sha256=task["proposal_sha256"],operator_confirmation="I_APPROVE_THIS_PLAN")
  result=approve_task(task["id"],good); self.assertEqual(result["status"],"approved_plan_only"); self.assertFalse(result["execution_enabled"])
  self.assertEqual([e["event"] for e in audit_for_task(task["id"])],["proposal_created","plan_approved"])
 def test_rejects_unbounded_scope(self):
  p=self.proposal().model_copy(update={"scope":"0.0.0.0/0"})
  with self.assertRaisesRegex(ValueError,"Scope must be"): validate_proposal(p)
 def test_rejects_wrong_agent_for_task(self):
  p=self.proposal().model_copy(update={"agent_id":"osint-researcher"})
  with self.assertRaisesRegex(ValueError,"not authorized"): validate_proposal(p)
if __name__=="__main__": unittest.main()
