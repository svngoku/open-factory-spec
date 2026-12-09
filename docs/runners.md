# Runners (`runners/<name>.yaml`)

**Runners** define the reproducible execution sandboxes used by worker and scorer runs—their operating system, CPU architecture, container image or OS version, compute resources, setup commands, and optional GUI capabilities.

Decoupling runners into standalone YAML files lets multiple workers and scorers share the same environment while specialized workers (such as an iOS verifier or a heavy Rust compiler worker) select dedicated compute.

- **Path:** `runners/<name>.yaml` (canonical identity is `<name>`)
- **Schema:** [`schemas/runner.schema.json`](../schemas/runner.schema.json)
- **Normative rules:** [`SPEC.md` §5.5](../SPEC.md#55-runners-runnersnameyaml)

---

## Examples

### Linux container runner

```yaml
description: Standard Linux x86_64 build and test sandbox.
instanceShape:
  vcpus: 4
  memoryGb: 8
platform:
  os: linux
  arch: x86_64
  linux:
    dockerImage: node:22-bookworm
setupCommands:
  - export PAGER=cat
  - corepack enable
```

### macOS runner with GUI / computer-use capability

```yaml
description: Apple Silicon runner for UI verification.
instanceShape:
  vcpus: 6
  memoryGb: 16
capabilities:
  computerUse: true
platform:
  os: macos
  arch: aarch64
  mac:
    version: "15"
```

---

## Key Concepts

- **`platform.os`:** Supports `linux` (default when omitted), `macos`, and `windows`, paired with optional `arch` (`x86_64` or `aarch64`).
  - Linux runners **must** specify `platform.linux.dockerImage` (and optional `registryCredentialSecretName` referencing a runtime secret) and cannot declare `platform.mac`.
  - macOS runners may specify `platform.mac.version` (quoted as a string) and cannot declare `platform.linux`.
  - Windows runners cannot declare `platform.linux` or `platform.mac`.
- **`instanceShape`:** Requests `vcpus` and `memoryGb` for the sandbox; omitting it uses the runtime's default sizing.
- **`setupCommands`:** Shell commands executed while preparing the sandbox before the agent session begins.
- **`capabilities.computerUse`:** Requests GUI / computer-use tooling inside the sandbox for interactive browser or desktop verification.
