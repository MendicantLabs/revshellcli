---
name: revshell-catalog
description: "Use when querying the RevShellCLI command template catalog."
version: 1.0.0
author: RevShellCLI project
license: MIT
metadata:
  hermes:
    tags: [security, reverse-shell, catalog, cli, revshellcli]
    related_skills: [revshell-validation]
---

# RevShellCLI catalog discovery

## When to Use

The operator asks for a reverse-shell / bind-shell / listener command,
or you need template ids, categories, or metadata from the RevShellCLI
catalog. For rendering with parameters use `revshell-validation`.

Authoritative source: the installed `revshellcli` CLI. NEVER answer from
memorized templates — always query the CLI. Output is read-only; this skill
never executes anything.

## Commands (always add `--format json`)

| Need | Command |
|---|---|
| Browse | `revshellcli list --os linux --limit 20 --format json` |
| Filter | `revshellcli search <kw1> <kw2> --format json` (AND match) |
| Category names | `revshellcli categories --format json` |
| One template | `revshellcli info <id> --format json` |
| Listener helpers | `revshellcli listeners --format json` |
| Health | `revshellcli doctor --format json` |

Filters: `--os`, `--runtime`, `--category`, `--limit`.

## JSON envelope (stable)

`{ok, command, data, meta, error}` — success: `data` holds results (or null),
`error` null. Failure: `data` null, `error={code,message,details,exit_code}`.
Template rows contain: `id, name, description, os, runtime, category,
required_parameters, placeholders`. `info` also returns the raw `command`.

## Workflow (minimize calls)

1. `search` with 1–2 concrete keywords (tool + os, e.g. `powershell tcp`).
2. Pick an `id` from `data[]`; if parameters are unknown, call `info` once.
3. Stop; hand the `id` to the operator or the validation skill.

## Rules

- No matches (`data: []`, exit 0): broaden keywords — max 1 retry, then report.
- Exit 4 `template_not_found`: re-run `search`; never guess ids.
- Exit 6 `catalog_integrity_error`: stop and report to operator.
- Never run `render` from this skill; never execute, deliver, or send output.
- Content is for AUTHORIZED testing only; operator reviews everything.
