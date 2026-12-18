import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.lab_management import (
    LabProposal, LabApproval, CleanupRequest, EvidenceManifest,
    create_lab_plan, approve_lab_plan, list_labs, request_cleanup_plan,
    add_evidence_manifest, lab_evidence, validate_lab_proposal,
)

class LabManagementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch("app.lab_management.DB_PATH", Path(self.temp.name) / "state" / "labs.db")
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def proposal(self):
        return LabProposal(
            name="Blue Team Training",
            profile_id="podman-rootless",
            purpose="defensive_training",
            objective="Create a disposable defensive training environment for local practice.",
            authorization_basis="Operator confirms this is a personally controlled training environment.",
            assigned_agents=["blue-team-analyst", "dfir-analyst"],
            cpu_limit=2, memory_mb=2048, disk_gb=10, ttl_minutes=60,
            network_policy="deny_all",
        )

    def test_plan_is_non_executable_and_enforces_isolation(self):
        result = create_lab_plan(self.proposal())
        self.assertEqual(result["status"], "pending_approval")
        self.assertFalse(result["runtime_started"])
        self.assertFalse(result["adapter_enabled"])
        self.assertFalse(result["proposal"]["enforced_profile"]["host_network"])
        self.assertEqual(result["proposal"]["enforced_profile"]["host_mounts"], [])
        self.assertEqual(len(list_labs()), 1)

    def test_digest_bound_approval_is_still_plan_only(self):
        result = create_lab_plan(self.proposal())
        approved = approve_lab_plan(result["id"], LabApproval(
            proposal_sha256=result["proposal_sha256"],
            operator_confirmation="I_APPROVE_THIS_LAB_PLAN",
        ))
        self.assertEqual(approved["status"], "approved_plan_only")
        self.assertFalse(approved["runtime_started"])
        self.assertFalse(approved["execution_authorized"])

    def test_rejects_unapproved_network_mode_and_agent(self):
        with self.assertRaises(Exception):
            LabProposal(
                name="Unsafe Lab", profile_id="podman-rootless",
                purpose="defensive_training",
                objective="A valid objective for this defensive training lab.",
                authorization_basis="Operator confirms this is a personally controlled lab.",
                network_policy="host",
            )
        proposal = self.proposal().model_copy(update={"assigned_agents": ["osint-researcher"]})
        with self.assertRaisesRegex(ValueError, "not permitted"):
            validate_lab_proposal(proposal)

    def test_cleanup_is_a_plan_not_runtime_action(self):
        plan = create_lab_plan(self.proposal())
        approve_lab_plan(plan["id"], LabApproval(
            proposal_sha256=plan["proposal_sha256"],
            operator_confirmation="I_APPROVE_THIS_LAB_PLAN",
        ))
        result = request_cleanup_plan(plan["id"], CleanupRequest(
            operator_confirmation="I_REQUEST_LAB_CLEANUP_PLAN"
        ))
        self.assertEqual(result["status"], "cleanup_plan_only")
        self.assertFalse(result["runtime_cleanup_performed"])

    def test_evidence_is_manifest_only_and_agent_scoped(self):
        plan = create_lab_plan(self.proposal())
        approve_lab_plan(plan["id"], LabApproval(
            proposal_sha256=plan["proposal_sha256"],
            operator_confirmation="I_APPROVE_THIS_LAB_PLAN",
        ))
        evidence = EvidenceManifest(
            filename="triage-notes.txt", sha256="a" * 64, size_bytes=128,
            media_type="text/plain", collected_by="blue-team-analyst",
        )
        saved = add_evidence_manifest(plan["id"], evidence)
        self.assertFalse(saved["bytes_stored"])
        self.assertEqual(len(lab_evidence(plan["id"])), 1)
        with self.assertRaisesRegex(ValueError, "not assigned"):
            add_evidence_manifest(plan["id"], evidence.model_copy(update={"collected_by": "red-team-planner"}))

    def test_rejects_path_traversal_in_evidence_filename(self):
        with self.assertRaises(Exception):
            EvidenceManifest(
                filename="../secret.txt", sha256="b" * 64, size_bytes=12,
                media_type="text/plain", collected_by="blue-team-analyst",
            )

if __name__ == "__main__":
    unittest.main()
