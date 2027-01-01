# SECURITY.md — RevShellCLI

## Scope and intended use

RevShellCLI is a catalog and template-rendering utility for **authorized**
security testing (penetration tests, red-team engagements, labs, CTFs)
conducted with explicit written permission from the owner of every target.

## What this tool does NOT do

By design the CLI:

- never executes generated command text,
- never delivers payloads or files to targets,
- never launches listeners or bind shells,
- never establishes or assists remote sessions,
- never performs network requests (fully offline; the catalog is bundled
  inside the package).

Rendering is pure string substitution that returns text for **operator
review**. Execution, delivery and targeting decisions remain entirely with
the human operator.

## Built-in guardrails

- IP parameters accept IPv4/IPv6 **literals only** — hostnames are rejected
  to reduce accidental off-scope targeting.
- Rendered output passes an unsafe-character gate (no unfilled placeholders,
  no shell metacharacter injection through parameters).
- Agent mode is opt-in and off by default: it requires a configuration file
  with an approved testing context and an active scope.
- Engagement scopes restrict which target IPs may be rendered; out-of-scope
  renders fail with `scope_error` (exit 7).
- Delivery configuration flags are fixed to `false` in the default config and
  the CLI implements no delivery features at all.

## Operator responsibilities

- Obtain authorization before testing any system you do not own.
- Review every rendered command before you choose to run it yourself.
- Keep engagement scopes accurate.
- Do not use this tool against systems outside your written scope.

## Reporting vulnerabilities

Report security issues in RevShellCLI through the repository's private
vulnerability reporting feature (GitHub → Security → Report a vulnerability).
Do not open public issues for security problems.

## Unsupported use

Misuse of this tool against unauthorized systems is outside its intended
purpose and may violate applicable laws.
