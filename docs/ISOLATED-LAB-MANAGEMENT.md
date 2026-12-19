# Isolated Lab Management

## Status: policy and lifecycle planning only

This milestone introduces a lab profile catalog, bounded resource policy, agent assignment rules, exact-digest human approval, lifecycle intent records, and evidence manifests. **It does not create, start, stop, snapshot, or delete Podman containers or virtual machines.** Runtime adapters remain disabled.

## Isolation profiles

| Profile | Intended runtime | Network | Host mounts | Privileged | Adapter |
|---|---|---|---|---|---|
| `podman-rootless` | Rootless Podman | Deny all | None | No | Disabled |
| `disposable-vm` | Dedicated disposable VM | Deny all | None | No | Disabled |

The profile object is policy metadata, not a runtime command. No image names, arbitrary command strings, host paths, device mappings, port forwards, Linux capabilities, or user-selected network modes are accepted.

## Resource ceilings

- CPU: 1–4 cores
- Memory: 512–8192 MiB
- Disk: 2–40 GiB
- Planned lifetime: 15–240 minutes

These are requested limits for a future adapter. This milestone does not enforce runtime quotas because no runtime is launched.

## Lifecycle

`pending_approval` → `approved_plan_only` → `cleanup_plan_only`

Approval is SHA-256-bound to the exact canonical proposal and requires an explicit operator confirmation string. It records approval only; it does not authorize execution or provision resources. Plans expire for approval after 15 minutes.

## Agent-to-lab authorization

Only the following specialist roles can be assigned to a lab: Red Team Planner, Blue Team Analyst, Purple Team Coordinator, DFIR Analyst, and DevSecOps Reviewer. Evidence registration additionally requires that the named collector is assigned to the lab. Assignment is metadata for future policy enforcement; it does not grant tool access.

## Evidence manifests

The API accepts safe filenames, a SHA-256 digest, byte count, media type, and assigned specialist identity. It does not accept arbitrary filesystem paths and does not store artifact bytes. Evidence transfer, immutable storage, malware scanning, retention, chain-of-custody signing, and access control remain unimplemented.

## Network policy

Only `deny_all` is accepted. The profile records `host_network=false`, no port forwards, no host mounts, no privileged mode, no capabilities, and no devices. This is a declared future runtime contract, not a verified firewall or namespace state.

## Read-only Podman capability probe

`GET /api/v1/labs/runtime/podman` runs only these fixed, read-only commands when Podman is installed:

- `podman version --format json`
- `podman info --format json`

The response reports executable availability, client version when parseable, rootless status, and Podman's reported seccomp/AppArmor/SELinux flags. Unknown values remain `unknown`; command failures and timeouts are reported without attempting remediation. This does not prove effective network isolation, user-namespace correctness, or sandbox safety. It never pulls images or creates/modifies runtime objects.

## Read-only isolation preflight

`GET /api/v1/labs/runtime/preflight` reports conservative observations for the current backend process and host: UID/GID namespace maps, subordinate ID range presence, current-process network namespace comparison with PID 1, current-process AppArmor and seccomp indicators, cgroup v2 controller availability, and Podman's rootless metadata.

Each check is `pass`, `fail`, or `unknown`; the aggregate is `ready`, `blocked`, or `unknown`. `ready` is only a preliminary signal. These checks do not inspect a newly created container, prove effective container isolation, or authorize runtime execution. No host settings are changed. The process-level AppArmor/seccomp observations must not be confused with Podman container enforcement.

## API

- `GET /api/v1/labs/profiles` — static profile catalog
- `GET /api/v1/labs` — plan inventory
- `POST /api/v1/labs` — create a lab plan
- `POST /api/v1/labs/{id}/approve` — approve exact plan, plan-only
- `POST /api/v1/labs/{id}/cleanup` — record cleanup intent, plan-only
- `POST /api/v1/labs/{id}/evidence` — register evidence metadata only
- `GET /api/v1/labs/{id}/evidence` — list evidence manifests
- `GET /api/v1/labs/{id}/audit` — list lab audit events

## Runtime adapter contract — disabled

`backend/app/runtime_adapter.py` defines the typed `LabRuntimeAdapter` lifecycle boundary and a `DisabledPodmanAdapter` implementation. The contract requires a digest-pinned image reference, rootless execution, network mode `none`, read-only root filesystem, no-new-privileges, all capabilities dropped, no host networking, no privileged mode, no host mounts, no devices, and no port forwarding. CPU, memory, disk request, PID count, and TTL are bounded by the model.

`GET /api/v1/labs/runtime/adapter` returns the adapter capability manifest. It explicitly reports `enabled=false`, `lifecycle_status=disabled`, and isolation/resource enforcement as `unverified`. Spec validation is metadata-only. Create/start/stop/delete raise a disabled-adapter error. No Podman command is generated or invoked by this contract. In particular, the disk field is a requested policy value, not evidence of a supported or enforced Podman disk quota.

The contract does not yet connect a lab approval record to a runtime instance, select or verify an approved image digest, enforce quotas, establish network isolation, supervise TTL, or verify cleanup. Those are mandatory gates before enabling lifecycle operations.

## Disposable-host integration harness

`backend/tests/test_podman_integration.py` contains an opt-in integration test. It is skipped during ordinary CI and local unit-test runs. It requires all of the following explicit operator settings:

~~~bash
export JARVIS_PODMAN_DISPOSABLE_HOST=YES
export JARVIS_RUN_PODMAN_INTEGRATION=YES
export JARVIS_PODMAN_TEST_IMAGE='registry.example/path/image@sha256:<64-hex-digest>'
~~~

The image must already be cached locally; the test uses `--pull=never`. The harness also requires Podman to positively report rootless mode. It creates one short-lived container with network mode none, read-only rootfs, no-new-privileges, all capabilities dropped, bounded CPU/memory/PID settings, and no host mounts or published ports. It inspects the applied container configuration, runs a fixed read-only-rootfs smoke test, and removes the test container in a `finally` cleanup path.

This is an operator-run test for a disposable, non-production Linux host—not a test to enable on a daily-use workstation. It does not verify network egress behavior from an external vantage point, enforce a disk quota, validate a VM adapter, or establish that every host kernel/runtime combination behaves identically. The harness has not been run against a physical Kodachi 10 host; that validation remains outstanding.
## Required before runtime adapters

1. Threat model and authorization review for each runtime.
2. Rootless Podman verification, user namespace checks, seccomp/AppArmor profile, and no-new-privileges.
3. VM hypervisor isolation, disposable snapshots, and host-device passthrough disabled.
4. Enforced network namespace with deny-by-default egress and no host networking.
5. Hard CPU, memory, disk, PID, and wall-clock quotas.
6. Secret and credential isolation.
7. Cancellation, watchdog, TTL expiry, and verified cleanup on failure.
8. Artifact quarantine, content hashing, malware scanning, immutable retention, and chain-of-custody.
9. Integration tests on a disposable non-production host.
10. Independent security review before enabling any execution adapter.
11. Disposable Kodachi-compatible integration host with isolated test network, synthetic data, and explicit teardown evidence.


## Phase 3B — Disposable-host verification harness (implemented, not executed)

The opt-in integration suite now separates four checks:

1. **Network isolation observation:** confirms Podman's configured network mode is `none`, no network attachments or published ports are present, and the container's `/proc/net/route` exposes no non-loopback route.
2. **Read-only filesystem and mount boundary:** checks the read-only root filesystem, empty host bind list, and a fixed write-denial smoke test.
3. **Resource configuration:** checks the runtime-reported memory, CPU, and PID limits plus dropped capabilities and no-new-privileges. This verifies configured values only; it does not perform stress testing or prove kernel enforcement under load.
4. **Abnormal-stop cleanup:** starts a bounded long-running test container, force-stops it, removes it, and confirms that a subsequent inspect cannot find it.

Every test requires both explicit disposable-host environment acknowledgements and a locally cached, digest-pinned image. The harness uses fixed argument arrays, `shell=False`, `--pull=never`, no host mounts, no published ports, and `--network=none`. Ordinary CI skips these tests.

**Not established by this harness:** external-vantage network egress denial, DNS behavior beyond the container route-table observation, CPU/memory/PID behavior under adversarial load, disk quota enforcement, TTL expiry, cancellation through a supervisor, cleanup after daemon/host failure, signed evidence, or Kodachi 10 compatibility. No test result is claimed until an operator runs the suite on an approved disposable Kodachi-compatible host and retains its output.

**Gate remains closed:** the production adapter is still disabled. Do not enable lifecycle methods based on configuration inspection alone. TTL supervision, cancellation, immutable runtime identity binding, signed lifecycle evidence, independent network verification, and security review remain required.


## Phase 3C — TTL plan supervisor and lifecycle evidence (implemented, plan-only)

A separate lifecycle module now records an approved proposal's TTL as a digest-bound plan, supports explicit cancellation, and provides an operator-triggered expiry sweep. The sweep transitions due entries to `expired_plan_only`; it does not run continuously and does not stop or delete containers. Lifecycle events are linked with per-lab SHA-256 hashes, and the evidence endpoint recomputes the chain to detect accidental or unauthorized record edits.

The evidence is **hash-chained, not digitally signed**. There is no protected signing key, external timestamp authority, immutable remote store, runtime/container identity binding, or cleanup attestation. A valid chain proves only internal consistency of the records returned by this local database. Runtime operations remain disabled.
