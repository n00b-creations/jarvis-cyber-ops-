# Clawd-on-Desk OpenClaw Plugin — Android Compatibility and Security Review

**Review status:** Partial static review based on source excerpts supplied from the local `clawd-on-desk` checkout on 2026-12-19. This is not a complete repository audit, runtime test, Android compatibility test, or approval to install/register the plugin. The remaining plugin runtime and JSON utility source still need inspection.

## Scope and provenance

Reviewed excerpts:
- `hooks/openclaw-install.js`
- `hooks/cleanup-integrations.js` references
- `hooks/openclaw-plugin/index.js` (partial)
- OpenClaw agent adapter (complete excerpt)
- `hooks/json-utils.js` (partial)
- Installer and plugin test excerpts

The local checkout was previously reported to have a clean Git working tree at commit `74f717a1`. The Android node must remain a separate profile/adapter; this desktop Electron application is not assumed to run on Android.

## Component classification

The Clawd OpenClaw integration is a **lifecycle telemetry plugin**, not an OpenClaw Gateway, Android runtime, remote shell, or task execution bridge.

The adapter excerpt declares:
- `eventSource: "plugin-event"`
- no HTTP hook, permission approval, mobile permission observation, notification hook, interactive bubble, or subagent capability
- an event map for session/model/tool lifecycle events

The plugin must not be described as providing remote command execution or permission mediation.

## Confirmed findings

### CDO-01 — Plugin path ownership check is too broad

The installer helper `findPluginPathIndex()` matches an exact normalized path or any absolute path whose basename is `openclaw-plugin`.

**Risk:** an unrelated plugin directory with the same basename may be treated as Clawd-owned during stale-path migration or cleanup.

**Required change:** identify ownership using an exact canonical path plus an explicit Clawd ownership marker/manifest. Never claim an arbitrary basename match. Add tests with unrelated paths named `openclaw-plugin` and verify they are preserved.

### CDO-02 — Unregistration can remove an entry without proving path ownership

The supplied `unregisterOpenClawPlugin()` excerpt removes the plugin entry by plugin ID even when it did not find a matching managed path in `plugins.load.paths`.

**Risk:** cleanup may remove an entry that was not created or exclusively managed by this integration.

**Required change:** require positive ownership evidence before removing either the path or the plugin entry. If ownership is ambiguous, return a structured skipped result and leave the configuration unchanged.

### CDO-03 — Registration overwrites existing entry settings

The supplied `ensureOpenClawConfigLinked()` excerpt sets `enabled: true` and `hooks.allowConversationAccess: false`.

**Risk:** registration can overwrite an operator's existing plugin state. The conversation-access value is restrictive, but silently changing an existing administrator choice is still a configuration ownership problem.

**Required change:** preserve existing user-managed values by default. For a new Clawd-owned entry, set secure defaults. If a migration requires changing an existing value, report the proposed change and require explicit operator approval.

### CDO-04 — CLI fallback process bounds need review

The supplied `installViaCli()` and `uninstallViaCli()` excerpts use `spawnSync` without visible timeout or `maxBuffer` bounds.

**Risk:** a hung CLI can block the Electron process; unexpectedly large output can exhaust memory.

**Required change:** add a conservative timeout, bounded output buffer, explicit environment allowlist, and structured handling for timeout, signal, and non-zero exit. Prefer avoiding synchronous process execution in application startup paths.

### CDO-05 — Shell discovery may not be portable to Termux

The supplied `hasOpenClawCommand()` excerpt probes `/bin/zsh`, `/bin/bash`, and `sh -lc`.

**Risk:** Termux uses a nonstandard prefix and may not provide these conventional paths. Shell-based discovery may therefore fail or produce different results.

**Required change:** use a platform-aware executable lookup against an explicit PATH. Do not assume desktop Unix paths exist on Android. Keep Android discovery in a separate adapter.

### CDO-06 — Runtime payload includes host/workspace metadata

The partial runtime constructs payload fields including working directory, process IDs/chain, editor, session IDs, tool names, and tool-use identifiers.

**Risk:** these values can disclose workspace layout, local process topology, or operational metadata. They are not needed for the initial Android node health/lifecycle view.

**Required change:** Android profile must omit cwd, PID/process chain, editor, tool arguments/results, prompt/model content, environment, and credentials by default. Use a minimized, versioned event schema with only node ID, agent ID, allowlisted event/state, timestamp, and a random event correlation ID.

### CDO-07 — HTTP destination and timeout behavior are not yet verified

The partial runtime imports `http.request`, declares legacy port candidates `23333–23337`, and declares `POST_TIMEOUT_MS = 1000`. The actual request implementation and destination validation were not included in the supplied excerpt.

**Risk:** it is not yet established that the plugin can only contact loopback, that redirect/host behavior is constrained, or that the timeout is enforced.

**Required change before Android reuse:** inspect the complete transport implementation. Require a fixed loopback host, explicit port allowlist, bounded request body, bounded response handling, enforced connection/request timeout, and no redirects or externally supplied destination host. Do not infer these controls from the timeout constant alone.

### CDO-08 — JSON atomic-write helper is only partially reviewed

The supplied excerpt shows sibling temporary-file writes followed by rename, cleanup on error, backup creation with exclusive creation for generated names, and backup permission hardening to mode 0600 where supported. The complete backup wrapper and final write path were not supplied.

**Risk:** atomic rename alone does not prove durable writes, concurrent-write protection, symlink resistance, or safe behavior for explicit backup paths.

**Required change:** inspect the remainder of `hooks/json-utils.js` before relying on its safety properties. Add tests for interrupted writes, pre-existing backup targets, symlink targets, concurrent writers, permissions, and rollback.

## Positive observations (limited to supplied excerpts)

- The shown plugin runtime imports Node built-ins and does not show `child_process` or Electron APIs.
- The supplied adapter explicitly declares permission-approval and mobile-observation capabilities as false.
- The supplied test excerpts check that sensitive prompt/model/tool result fields are omitted from telemetry.
- The installer appears to require an existing strict-JSON OpenClaw configuration and skips when OpenClaw or its config is absent; the full helper implementation still needs review.

These observations are limited to the excerpts and are not a complete security conclusion.

## Android integration decision

Do not install or register the desktop plugin on the Android node as-is.

Implement a separate Android adapter with these initial properties:
- local lifecycle/health reporting only;
- loopback-only transport;
- fixed destination and port allowlist;
- minimal event schema and strict key allowlist;
- no cwd, PID chain, editor, prompt, model input/output, tool arguments/results, environment, or credential fields;
- no arbitrary command or task execution;
- no permission-approval claims;
- no dependency on Electron or the desktop UI;
- remote task execution disabled.

A proposed source layout (not yet implemented):
- `integrations/android/android-adapter.js`
- `integrations/android/transport.js`
- `integrations/android/privacy.js`
- `integrations/android/policy.js`
- `integrations/android/health.js`
- `integrations/android/config.js`
- `tests/android/transport.test.js`
- `tests/android/privacy.test.js`
- `tests/android/policy.test.js`
- `tests/android/adapter.test.js`

## Required source still outstanding

Before adapting or modifying Clawd source, inspect the complete current versions of:
- `hooks/openclaw-plugin/index.js`
- `hooks/openclaw-plugin/openclaw.plugin.json`
- `hooks/json-utils.js`
- relevant plugin and installer tests
- package scripts and plugin packaging/manifest configuration

Also capture the exact local repository remote and current commit before any source changes. No local source files have been modified by this review.

## Validation status

- Static review: partial, based on user-supplied excerpts.
- Unit tests: not executed in this review.
- Android runtime compatibility: unverified.
- HTTP transport security: unverified.
- Installer/cleanup ownership safety: findings identified; fixes not implemented.
- Android adapter: proposed only; not implemented.
- OpenClaw Gateway installation: not performed.
- Remote task execution: disabled/not implemented.


## Additional runtime findings — complete supplied plugin runtime

The user subsequently supplied the complete `hooks/openclaw-plugin/index.js` and the plugin manifest.

### CDO-09 — Transport is loopback-bound, but the receiver is not authenticated

**Verified in supplied source:** `postJsonToClawd()` (implemented as `postStateToClawd()` and `postJsonToPort()`) uses Node's `http.request` with `hostname: "127.0.0.1"`, path `/state`, and POST. The candidate ports are the cached port, a runtime-config port accepted only when `runtime.json` declares `app: "clawd-on-desk"`, and legacy ports 23333–23337. The request has a one-second timeout. The response is treated as Clawd when the `x-clawd-server` header equals `clawd-on-desk`.

**Risk:** the response header is identification, not authentication. A different local process that binds a candidate port can impersonate the receiver and obtain telemetry. The runtime configuration's app marker does not authenticate the process listening on that port.

**Required change:** Android transport must use an authenticated local receiver (for example, a random per-install secret stored with restrictive file permissions and compared in constant time), a fixed loopback destination, and a configured port rather than scanning legacy ports. Never put the token in logs or event payloads. Consider a Unix-domain socket if supported by both endpoints. Add tests for wrong/missing token, spoofed response header, wrong port, timeout, connection refusal, and oversized response.

### CDO-10 — One-second timeout is present, but request/response bounds are incomplete

**Verified in supplied source:** the HTTP request sets `timeout: 1000`, destroys the request on timeout, and resolves false on request errors. The response body is drained with `res.resume()`; no response body is parsed.

**Risk:** no explicit response-size cap or event-payload-size cap is visible. Several payload values originate in event/context fields and are not length-limited. A malicious or faulty local listener could send an unbounded response stream. Node's request timeout behavior should be regression-tested rather than assumed to be a total wall-clock deadline for every phase.

**Required change:** enforce a small maximum serialized event size before writing, cap response bytes, enforce an overall deadline, and stop reading/destroy the response when a limit is exceeded.

### CDO-11 — Session and host metadata are transmitted

**Verified in supplied source:** payload fields include `session_id`, `session_title` (actually derived from the OpenClaw agent display name), `cwd`, `agent_pid`, optional source PID/process chain/editor, tool name/tool-use ID, run ID, and call ID. The payload also includes agent ID, hook source, state, event, and selected event metadata such as session-end reason or an error-present boolean.

**Positive boundary:** the supplied implementation does not serialize prompt text, model input/output, tool arguments, tool results, or raw error messages into the constructed payload. The after-tool-call handler reduces error data to `error_present: true`.

**Risk:** working directory, PIDs, session/run/call identifiers, and tool metadata can still expose workspace and operational details. The Android node does not need them for basic lifecycle status.

**Required change:** Android adapter should construct its own allowlisted payload from scratch. Do not forward or spread the desktop plugin payload. Default to node ID, agent ID, event/state, timestamp, schema version, and random correlation ID only.

### CDO-12 — Agent display-name lookup reads the OpenClaw configuration

**Verified in supplied source:** the plugin reads `openclaw.json`, caches `agents.list` by file modification time, and maps session keys of the form `agent:<id>:...` to a display name/emoji. Session title is therefore an agent label, not necessarily a conversation title.

**Risk:** malformed or unexpectedly large configuration files can cause synchronous reads/parsing in the plugin hook path; the lookup also adds configuration-derived metadata to telemetry.

**Required change:** Android status reporting should not read or transmit the full OpenClaw agent configuration. If a display label is needed, use a bounded, locally configured label with strict length limits.

### Manifest observation

The supplied `openclaw.plugin.json` declares startup activation and an empty configuration schema with `additionalProperties: false`. This means the current plugin does not expose configuration fields for an Android-specific endpoint or authentication secret. Do not add Android transport configuration to the desktop plugin manifest as a shortcut; keep it in the separate Android profile.

## Updated review status

- Complete supplied plugin runtime: statically reviewed.
- Transport destination: verified loopback-only in the supplied runtime.
- Transport receiver authentication: absent in the supplied runtime; response-header check only.
- Request timeout: configured to one second; full size/deadline bounds are not established.
- Telemetry fields: enumerated; Android should use a separate minimal schema.
- Plugin manifest: supplied and reviewed.
- JSON utilities: still partial; the supplied output ends partway through the module.
- Tests: the user's `rg` search returned no matching test paths; this does not establish that tests are absent. The test directory layout and runner still need inspection.
- Android adapter and tests: not implemented or executed.


## Focused regression test results — 2026-12-19

The user ran the following focused test commands from the local `clawd-on-desk` checkout at the previously reported commit `74f717a1`. The results below are transcribed from the user's terminal output; they have not been independently rerun by this documentation update.

| Suite | Passed | Failed | Duration |
|---|---:|---:|---:|
| `test/openclaw-install.test.js` | 12 | 0 | 442.13 ms |
| `test/openclaw-plugin.test.js` | 19 | 0 | 646.75 ms |
| `test/local-port-clients.test.js` | 7 | 0 | 1,831.65 ms |
| **Total** | **38** | **0** | — |

### What these tests establish

- Installer tests cover skip behavior when OpenClaw/config is absent, no config creation during startup sync, strict-JSON linking, idempotence, stale absolute path migration, include-directive fallback, opt-in CLI fallback, and unregister behavior.
- Runtime tests cover plugin registration without SDK imports, absence of `child_process`, redaction of tool payload/result/error strings, agent display-name lookup and cache behavior, session-title normalization, and lifecycle event mapping/debouncing.
- Local-port tests cover shared dynamic-port semantics, stale-owner rejection, client migration, restart hints, and recovery behavior across several integrations.

### Important limitations

- These are focused regression suites, not the complete repository test suite.
- Passing tests do not resolve the ownership concern in CDO-01: the existing test explicitly treats a stale absolute path with the basename `openclaw-plugin` as managed. That behavior is currently tested, but its ownership semantics remain a security design concern.
- Passing tests do not add receiver authentication to the desktop runtime or prove Android compatibility.
- The local-port suite emitted Node's experimental `stripTypeScriptTypes` warning; it did not fail the suite.
- No Android Gateway installation, Android adapter implementation, remote execution, or Kodachi integration was performed.

### Updated validation status

- Focused installer/runtime/local-port tests: **38 passed, 0 failed**, according to user-provided terminal output.
- Full repository test suite: not yet run.
- Static review findings CDO-01 through CDO-12: remain open unless separately fixed and verified.
- Android adapter and Android device validation: not implemented.
- OpenClaw Gateway installation: not performed.
- Remote task execution: disabled/not implemented.
