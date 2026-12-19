import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from app.lab_management import LabProposal, LabApproval, create_lab_plan, approve_lab_plan
from app.lifecycle_supervisor import (
    TTLPlanRequest, TTLCancelRequest, schedule_ttl_plan, cancel_ttl_plan,
    sweep_due_ttl_plans, lifecycle_status, lifecycle_evidence,
)


class LifecycleSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch("app.lab_management.DB_PATH", Path(self.temp.name) / "state" / "labs.db")
        self.patch.start()
        # lifecycle_supervisor imports the same path object; patch it explicitly.
        self.lifecycle_patch = patch("app.lifecycle_supervisor.DB_PATH", Path(self.temp.name) / "state" / "labs.db")
        self.lifecycle_patch.start()

    def tearDown(self):
        self.lifecycle_patch.stop()
        self.patch.stop()
        self.temp.cleanup()

    def create_approved(self):
        proposal = LabProposal(
            name="TTL Verification Lab", profile_id="podman-rootless",
            purpose="defensive_training",
            objective="Create a disposable defensive training environment for local practice.",
            authorization_basis="Operator confirms this is a personally controlled training environment.",
            assigned_agents=["blue-team-analyst"], ttl_minutes=15,
        )
        plan = create_lab_plan(proposal)
        approve_lab_plan(plan["id"], LabApproval(
            proposal_sha256=plan["proposal_sha256"],
            operator_confirmation="I_APPROVE_THIS_LAB_PLAN",
        ))
        return plan

    def test_schedule_is_plan_only_and_bound_to_approved_digest(self):
        plan = self.create_approved()
        result = schedule_ttl_plan(plan["id"], TTLPlanRequest(
            operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN"
        ))
        status = lifecycle_status(plan["id"])
        self.assertEqual(status["status"], "scheduled_plan_only")
        self.assertEqual(status["proposal_sha256"], plan["proposal_sha256"])
        self.assertFalse(result["runtime_started"])
        self.assertFalse(result["runtime_operations_enabled"])

    def test_duplicate_schedule_is_rejected(self):
        plan = self.create_approved()
        request = TTLPlanRequest(operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN")
        schedule_ttl_plan(plan["id"], request)
        with self.assertRaisesRegex(ValueError, "already exists"):
            schedule_ttl_plan(plan["id"], request)

    def test_cancel_records_intent_without_stopping_runtime(self):
        plan = self.create_approved()
        schedule_ttl_plan(plan["id"], TTLPlanRequest(
            operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN"
        ))
        result = cancel_ttl_plan(plan["id"], TTLCancelRequest(
            operator_confirmation="I_CANCEL_LAB_TTL_PLAN"
        ))
        self.assertEqual(result["status"], "cancelled_plan_only")
        self.assertFalse(result["runtime_stop_performed"])
        self.assertEqual(lifecycle_status(plan["id"])["status"], "cancelled_plan_only")

    def test_expiry_sweep_marks_plan_only_and_is_idempotent(self):
        plan = self.create_approved()
        schedule_ttl_plan(plan["id"], TTLPlanRequest(
            operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN"
        ))
        expiry = datetime.fromisoformat(lifecycle_status(plan["id"])["expires_at"])
        result = sweep_due_ttl_plans(expiry + timedelta(seconds=1))
        self.assertEqual(result["expired_plan_count"], 1)
        self.assertFalse(result["runtime_operations_performed"])
        self.assertEqual(lifecycle_status(plan["id"])["status"], "expired_plan_only")
        self.assertEqual(sweep_due_ttl_plans(expiry + timedelta(minutes=1))["expired_plan_count"], 0)

    def test_chain_verifies_schedule_cancel_and_contains_no_runtime_claim(self):
        plan = self.create_approved()
        schedule_ttl_plan(plan["id"], TTLPlanRequest(
            operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN"
        ))
        cancel_ttl_plan(plan["id"], TTLCancelRequest(
            operator_confirmation="I_CANCEL_LAB_TTL_PLAN"
        ))
        evidence = lifecycle_evidence(plan["id"])
        self.assertTrue(evidence["chain_valid"])
        self.assertEqual(evidence["event_count"], 2)
        self.assertFalse(evidence["cryptographic_signature_present"])
        self.assertFalse(evidence["runtime_identity_bound"])

    def test_unknown_and_unapproved_labs_cannot_schedule(self):
        with self.assertRaises(KeyError):
            schedule_ttl_plan("missing", TTLPlanRequest(
                operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN"
            ))
        proposal = LabProposal(
            name="Pending TTL Lab", profile_id="podman-rootless",
            purpose="defensive_training",
            objective="Create a disposable defensive training environment for local practice.",
            authorization_basis="Operator confirms this is a personally controlled training environment.",
        )
        plan = create_lab_plan(proposal)
        with self.assertRaisesRegex(ValueError, "approved"):
            schedule_ttl_plan(plan["id"], TTLPlanRequest(
                operator_confirmation="I_SCHEDULE_LAB_TTL_PLAN"
            ))


if __name__ == "__main__":
    unittest.main()
