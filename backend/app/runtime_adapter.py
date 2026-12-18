"""Disabled Podman adapter contract.

This module defines and validates a future runtime request. It intentionally does not
construct shell commands, invoke Podman, create resources, or mutate the host.
"""
from __future__ import annotations

from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AdapterDisabledError(RuntimeError):
    """Raised when a lifecycle operation is attempted on a disabled adapter."""


class PodmanLabSpec(BaseModel):
    """Narrow, immutable contract for a future disposable rootless Podman lab."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    lab_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]*$")
    image_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    cpu_limit: int = Field(ge=1, le=4)
    memory_mb: int = Field(ge=512, le=8192)
    disk_limit_gib: int = Field(ge=2, le=40)
    pids_limit: int = Field(default=256, ge=32, le=1024)
    ttl_minutes: int = Field(ge=15, le=240)
    rootless_required: Literal[True] = True
    network_mode: Literal["none"] = "none"
    read_only_rootfs: Literal[True] = True
    no_new_privileges: Literal[True] = True
    drop_all_capabilities: Literal[True] = True
    host_network: Literal[False] = False
    privileged: Literal[False] = False
    host_mounts: tuple[()] = ()
    devices: tuple[()] = ()
    port_forwards: tuple[()] = ()

    @field_validator("image_digest")
    @classmethod
    def require_pinned_digest(cls, value: str) -> str:
        if not value.startswith("sha256:"):
            raise ValueError("A pinned sha256 image digest is required; tags are not accepted")
        return value


class AdapterCapabilityManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    adapter_id: str
    runtime: Literal["podman"]
    adapter_version: str
    enabled: Literal[False] = False
    inspection_only: Literal[True] = True
    lifecycle_operations: tuple[str, ...] = ("create", "start", "stop", "delete")
    lifecycle_status: Literal["disabled"] = "disabled"
    image_digest_pinning: Literal["required"] = "required"
    network_isolation: Literal["unverified"] = "unverified"
    rootless_enforcement: Literal["unverified"] = "unverified"
    resource_limit_enforcement: Literal["unverified"] = "unverified"
    cleanup_verification: Literal["unavailable"] = "unavailable"
    host_mutations_performed: Literal[False] = False


@runtime_checkable
class LabRuntimeAdapter(Protocol):
    """Lifecycle boundary; implementations must independently enforce this contract."""

    def manifest(self) -> AdapterCapabilityManifest: ...

    def validate(self, spec: PodmanLabSpec) -> dict: ...

    def create(self, spec: PodmanLabSpec) -> dict: ...

    def start(self, lab_id: str) -> dict: ...

    def stop(self, lab_id: str) -> dict: ...

    def delete(self, lab_id: str) -> dict: ...


class DisabledPodmanAdapter:
    """Contract-only adapter. All lifecycle methods fail closed."""

    def manifest(self) -> AdapterCapabilityManifest:
        return AdapterCapabilityManifest(
            adapter_id="podman-rootless",
            runtime="podman",
            adapter_version="0.1.0-contract",
        )

    def validate(self, spec: PodmanLabSpec) -> dict:
        return {
            "valid": True,
            "lab_id": spec.lab_id,
            "runtime": "podman",
            "execution_enabled": False,
            "runtime_mutations_performed": False,
            "message": "Specification is structurally valid; no runtime capability or isolation has been verified.",
        }

    def create(self, spec: PodmanLabSpec) -> dict:
        raise AdapterDisabledError("Podman provisioning is disabled; no runtime was started")

    def start(self, lab_id: str) -> dict:
        raise AdapterDisabledError("Podman lifecycle operations are disabled")

    def stop(self, lab_id: str) -> dict:
        raise AdapterDisabledError("Podman lifecycle operations are disabled")

    def delete(self, lab_id: str) -> dict:
        raise AdapterDisabledError("Podman lifecycle operations are disabled")


def get_podman_adapter_manifest() -> dict:
    return DisabledPodmanAdapter().manifest().model_dump()
