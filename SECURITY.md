# Security Policy

This document describes BloodyPi's security boundary, credential handling, and vulnerability reporting scope.

## Trust boundary and OS permissions

BloodyPi runs locally with the operating system permissions of the launching user and process. It does not sandbox subprocesses spawned by the `bash` tool or arbitrary commands executed by the agent. Users are responsible for monitoring operations or running `./bloodypi` inside a container or virtual machine when stronger isolation is required.

BloodyPi treats the local user account and files writable by that account as inside the same trust boundary as the `./bloodypi` process. If an attacker can modify files in the user's home directory, workspace, shell startup files, environment variables, `~/.bloodypi/agent/`, or `.bloodypi/`, they can influence BloodyPi. Reports that depend on prior local write access are out of scope unless they demonstrate how BloodyPi itself grants that access or crosses an OS privilege boundary.

Only run BloodyPi inside trusted repositories and install trusted skill, prompt, and theme packs. Files such as `AGENTS.md`, project prompts, or source comments can inject instructions into the coding agent.

## Compile-time capabilities (`workspace.blood`)

Blood `0.0.26` enforces explicit `needs { ... }` effect capabilities at compile time, and `workspace.blood` grants `.Fs` and `.Net` only through declared modules (`http`, `tls`, `tls.io`). These grants govern compile-time package access within Blood code. They do not restrict OS-level child processes launched by `bash` or external editors.

## Credential handling (`std.Redacted`)

API keys, OAuth tokens, and bearer credentials in `pi_ai` and `pi_coding_agent` are wrapped in `std.Redacted` so they cannot be printed or logged accidentally through `Show` formatting, crash logs, or telemetry spans. Local credentials stored in `~/.bloodypi/agent/auth.json` are owned by the local user account.

## Reporting a vulnerability

Do not open a public issue for security-sensitive reports. Report vulnerabilities privately via GitHub Security Advisories for the repository and include:

- A description of the issue and its impact.
- Steps to reproduce, a minimal proof of concept, or sanitized logs (redact all credentials).
- Affected package, commit SHA, and configuration.
- Any known mitigations.

## Out of scope

- Local code execution or lack of OS sandboxing in the `bash` tool.
- Behavior of third-party MCP servers, skill packs, prompt templates, or Lua scripts approved by the user.
- Prompt injection via repository files, tool output, or model responses.
- Issues requiring prior write access to `~/.bloodypi`, workspace files, environment variables, or dotfiles.
- Exposed third-party or user-controlled credentials not leaked by BloodyPi itself.
- Resource exhaustion requiring trusted local configuration or user-initiated actions.
