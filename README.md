# RevShellCLI

Offline-first CLI catalog of reverse-shell command templates, derived from
[0dayCTF/reverse-shell-generator](https://github.com/0dayCTF/reverse-shell-generator)
(MIT). RevShellCLI **renders command text for operator review only** — it
never executes, delivers, transmits, or listens.

For authorized security testing only. See [SECURITY.md](SECURITY.md).

## Install

```bash
pip install revshellcli            # once published to PyPI
# or from a checkout:
pip install .
# or from a built wheel:
pip install dist/revshellcli-0.1.0-py3-none-any.whl
```

Python >=3.14. **Zero runtime dependencies** (stdlib only). The catalog
(135 templates, 17 listener commands) is bundled inside the package; no
network access and no dependency on the upstream repository after install.

## Quick start

```bash
revshellcli list --os linux --limit 5
revshellcli search bash bash --limit 5      # AND keyword search
revshellcli info bash-i
revshellcli render bash-i --ip 192.0.2.1 --port 4444 --shell bash
revshellcli listeners
revshellcli doctor
```

Every command supports `--format json` (stable machine-readable envelope) or
the default human-readable `text`.

## Commands

| Command | Purpose |
|---|---|
| `list` | List templates (`--os`, `--runtime`, `--category`, `--limit`) |
| `search KEYWORD [KEYWORD…]` | AND keyword search across id/name/description/command |
| `categories` | Categories with counts |
| `info ID` | Full metadata + raw command for one template |
| `render ID --ip A --port P [--shell S] [--name N] [--scope ID]` | Render template text (validated inputs; never executed) |
| `listeners` | Listener helper commands |
| `doctor` | Self-check: catalog, config, write access, agent-mode state |
| `catalog status\|validate\|stats` | Catalog provenance, integrity, counts |
| `config init\|show\|validate` | Manage local configuration (`~/.config/revshellcli/config.json`, override with `REVSHELLCLI_CONFIG`) |
| `config scope add --id ID --name NAME --allowed-hosts CIDR/IP,…` | Define engagement scopes |
| `config scope list\|remove` | Manage scopes |
| `config set-testing-context --scope-id ID --approval-reference REF` | Operator-approved agent testing context |
| `version` | Print version |

## Agent mode

`--agent` marks a request as agent-assisted. It is **opt-in and disabled by
default**: the CLI rejects agent requests unless the config has an enabled
agent mode, an approved testing context, and an active scope. Agent-assisted
rendering additionally requires `--scope` matching the active scope, and the
rendered target IP must fall inside that scope.

```bash
revshellcli config init
revshellcli config scope add --id lab1 --name "Lab range" --allowed-hosts 192.0.2.0/24
revshellcli config set-testing-context --scope-id lab1 --approval-reference "engagement-2026-11"
revshellcli render bash-i --ip 192.0.2.1 --port 4444 --shell bash --scope lab1 --agent --format json
```

## JSON envelope

```json
{
  "ok": true,
  "command": "render",
  "data": { "template_id": "bash-i", "rendered_command": "…", "substitutions": [ … ], "warnings": [ … ] },
  "meta": { "cli_version": "0.1.0", "agent_mode": true, "catalog_version": "<commit>", "execution": false },
  "error": null
}
```

Errors use the same envelope with `ok: false` and
`error: {code, message, details, exit_code}`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 2 | usage error (argparse) |
| 3 | `validation_error` |
| 4 | `template_not_found` |
| 5 | `config_error` |
| 6 | `catalog_integrity_error` |
| 7 | `scope_error` |
| 8 | `agent_mode_error` |

## Validation rules

- `--ip`: IPv4/IPv6 literals only; hostnames rejected.
- `--port`: integer 1–65535.
- `--shell`: shell path/name without metacharacters or whitespace.
- `--name`: `[a-z0-9_-]` identifier.
- Rendered output is re-checked for unfilled placeholders.
- Literal `{0}`-style tokens in templates (PowerShell/PHP artifacts) are
  preserved, never treated as parameters.

## Catalog maintenance

```bash
python3 scripts/import_upstream.py ../reverse-shell-generator   # re-import upstream data.js (needs node)
python3 scripts/validate_catalog.py                             # schema + checksum validation
```

Provenance and SHA-256 checksums live in `src/revshellcli/data/provenance.json`;
`revshellcli catalog validate` verifies them at load time.

## Agent skills

Companion skills for agentic frameworks (see `skills/`):

- `revshell-catalog` — catalog discovery/inspection via JSON commands.
- `revshell-validation` — parameter validation, rendering, scope/agent gating.

## Tests

```bash
pip install -e ".[dev]" && python -m pytest
```

## Development layout

```
pyproject.toml
src/revshellcli/          # package (stdlib only)
  cli.py catalog.py renderer.py validators.py config.py formatting.py errors.py
  data/{templates,listeners,provenance}.json
tests/                    # 84 pytest cases
scripts/                  # import_upstream.py, validate_catalog.py
skills/                   # revshell-catalog, revshell-validation
.github/workflows/ci.yml  # test matrix + wheel build
```

## License / attribution

RevShellCLI is MIT-licensed. The bundled catalog derives from
reverse-shell-generator by Ryan Montgomery (MIT); full attribution and the
pinned upstream commit are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
