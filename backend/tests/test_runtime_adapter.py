import unittest

from pydantic import ValidationError

from app.runtime_adapter import (
    AdapterDisabledError,
    DisabledPodmanAdapter,
    PodmanLabSpec,
)


class RuntimeAdapterContractTests(unittest.TestCase):
    def valid_spec(self, **overrides):
        values = {
            "lab_id": "lab-test-01",
            "image_digest": "sha256:" + "a" * 64,
            "cpu_limit": 2,
            "memory_mb": 2048,
            "disk_limit_gib": 10,
            "pids_limit": 256,
            "ttl_minutes": 60,
        }
        values.update(overrides)
        return PodmanLabSpec(**values)

    def test_valid_spec_is_immutable_and_strictly_isolated(self):
        spec = self.valid_spec()
        self.assertEqual(spec.network_mode, "none")
        self.assertTrue(spec.rootless_required)
        self.assertTrue(spec.read_only_rootfs)
        self.assertTrue(spec.no_new_privileges)
        self.assertTrue(spec.drop_all_capabilities)
        self.assertFalse(spec.host_network)
        self.assertFalse(spec.privileged)
        self.assertEqual(spec.host_mounts, ())
        with self.assertRaises(ValidationError):
            spec.cpu_limit = 4

    def test_rejects_mutable_or_unsafe_runtime_options(self):
        for override in (
            {"network_mode": "host"},
            {"host_network": True},
            {"privileged": True},
            {"read_only_rootfs": False},
            {"no_new_privileges": False},
            {"drop_all_capabilities": False},
            {"rootless_required": False},
            {"host_mounts": ("/:/host",)},
            {"devices": ("/dev/kvm",)},
            {"port_forwards": ("8080:80",)},
        ):
            with self.subTest(override=override):
                with self.assertRaises(ValidationError):
                    self.valid_spec(**override)

    def test_requires_digest_pinned_image_and_bounded_resources(self):
        for override in (
            {"image_digest": "docker.io/library/alpine:latest"},
            {"cpu_limit": 8},
            {"memory_mb": 16384},
            {"disk_limit_gib": 100},
            {"pids_limit": 4096},
            {"ttl_minutes": 5},
        ):
            with self.subTest(override=override):
                with self.assertRaises(ValidationError):
                    self.valid_spec(**override)

    def test_rejects_unknown_fields(self):
        with self.assertRaises(ValidationError):
            self.valid_spec(command="sh -c anything")

    def test_manifest_advertises_disabled_and_unverified_capabilities(self):
        adapter = DisabledPodmanAdapter()
        manifest = adapter.manifest().model_dump()
        self.assertFalse(manifest["enabled"])
        self.assertTrue(manifest["inspection_only"])
        self.assertEqual(manifest["lifecycle_status"], "disabled")
        self.assertEqual(manifest["network_isolation"], "unverified")
        self.assertEqual(manifest["resource_limit_enforcement"], "unverified")
        self.assertFalse(manifest["host_mutations_performed"])

    def test_validate_is_metadata_only_and_lifecycle_fails_closed(self):
        adapter = DisabledPodmanAdapter()
        result = adapter.validate(self.valid_spec())
        self.assertTrue(result["valid"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["runtime_mutations_performed"])
        with self.assertRaises(AdapterDisabledError):
            adapter.create(self.valid_spec())
        with self.assertRaises(AdapterDisabledError):
            adapter.start("lab-test-01")
        with self.assertRaises(AdapterDisabledError):
            adapter.stop("lab-test-01")
        with self.assertRaises(AdapterDisabledError):
            adapter.delete("lab-test-01")


if __name__ == "__main__":
    unittest.main()
