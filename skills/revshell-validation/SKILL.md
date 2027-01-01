---
name: revshell-validation
description: "Use when rendering RevShellCLI templates with parameters."
version: 1.0.0
author: RevShellCLI project
license: MIT
metadata:
  hermes:
    tags: [security, reverse-shell, validation, cli, revshellcli]
    related_skills: [revshell-catalog]
---

# RevShellCLI render validation

## When to Use

A template id and target parameters (IP/port/shell) are known and the
command text must be rendered and validated — interactively or via agent
mode. Finding template ids first: use `revshell-catalog`.

Renders command TEXT only via `revshellcli render`. The CLI never executes
output; you must never execute, deliver, or transmit it either. Operator
reviews all results.

## Render

`revshellcli render <id> --ip <IP> --port <PORT> [--shell <S>] [--name <N>] [--scope <id>] --format json`

Pass exactly the flags listed in the template's `required_parameters`
(from `info`/`search` output). Unknown/missing flags → exit 3.

## Validation rules (CLI-enforced)

- `--ip`: IPv4/IPv6 literal only; hostnames rejected (intentional guardrail —
  do not resolve names yourself to work around it).
- `--port`: 1–65535. `--shell`: no metacharacters/whitespace.
- `--name`: `[a-z0-9_-]+`. Literal `{0}` in templates is data, not a parameter.

## Agent mode (opt-in, default OFF)

`--agent` is rejected (exit 8) unless operator previously ran:
`config init` → `config scope add --id <id> --name <n> --allowed-hosts <cidr,..>`
→ `config set-testing-context --scope-id <id> --approval-reference <ref>`.
Agent renders REQUIRE `--scope <id>` equal to the active scope; rendered IP
must be inside that scope (else exit 7). Never approve/modify config or
scopes yourself — that is an operator action.

## Exit codes → action

| exit | code | action |
|---|---|---|
| 0 | — | return `data.rendered_command` to operator for review |
| 3 | validation_error | show `error.details` items verbatim; fix params, max 1 retry |
| 4 | template_not_found | re-run search (1x); never invent ids |
| 5 | config_error | report to operator; do not edit config |
| 6 | catalog_integrity_error | STOP; report |
| 7 | scope_error | STOP; report target is out of scope — never bypass |
| 8 | agent_mode_error | report remediation hint; operator must approve |

Max 1 automatic retry per command; after that, report and wait for operator.

## Result handling

Success `data`: `rendered_command`, `substitutions[]`, `warnings[]`.
Present verbatim in a code block labeled "for operator review — not executed".
`meta.execution` is always `false`.
