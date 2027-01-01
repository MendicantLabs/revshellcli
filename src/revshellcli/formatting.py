"""Response envelope and output formatting (JSON + human-readable text)."""
from __future__ import annotations

import json
import sys

from . import __version__


def envelope(command: str, data, meta: dict, error=None) -> dict:
    body = {
        "ok": error is None,
        "command": command,
        "data": data if error is None else None,
        "meta": meta,
        "error": None if error is None else {
            "code": error.error_code,
            "message": error.message,
            "details": error.details,
            "exit_code": error.exit_code,
        },
    }
    return body


def meta_base(provenance=None, agent_mode=False, **extra) -> dict:
    m = {
        "cli_version": __version__,
        "agent_mode": agent_mode,
        "catalog_version": provenance.get("source_commit") if provenance else None,
    }
    m.update(extra)
    return m


def emit(body: dict, fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(body, indent=2, ensure_ascii=False))
        return
    err = body.get("error")
    if err:
        print(f"error [{err['code']}]: {err['message']}", file=sys.stderr)
        details = err.get("details") or {}
        for issue in details.get("issues", []):
            print(f"  - {issue}", file=sys.stderr)
        for key, val in details.items():
            if key != "issues":
                print(f"  {key}: {val}", file=sys.stderr)
        return
    _text(body["command"], body["data"], body.get("meta") or {})


def _template_row(t) -> str:
    return (f"{t['id']:32s} | {t['name']:38s} | {', '.join(t['os']) or '-':18s} | "
            f"{t['category']:12s} | {', '.join(t['placeholders']) or 'none'}")


def _text(command: str, data, meta: dict) -> None:
    if command in ("list", "search"):
        count = meta.get("returned_count", len(data))
        print(f"{command} — {count} template(s) "
              f"[catalog {meta.get('catalog_version', '?')[:8]}, {meta.get('total_candidates', count)} matched]")
        for t in data:
            print(_template_row(t))
        if not data:
            print("(no matches)")
    elif command == "categories":
        for row in data:
            print(f"{row['category']:15s} {row['template_count']}")
    elif command == "info":
        print(f"id:         {data['id']}")
        print(f"name:       {data['name']}")
        print(f"description:{' ' if len(data['description']) < 40 else '\n            '}{data['description']}")
        print(f"os:         {', '.join(data['os']) or '-'}")
        print(f"runtime:    {data['runtime'] or '-'}")
        print(f"category:   {data['category']}")
        print(f"parameters: {', '.join(data['required_parameters']) or 'none'}")
        print("command:")
        for line in data["command"].splitlines():
            print(f"  {line}")
        print("render:     revshellcli render %s " % data["id"] +
              " ".join(f"--{p} <{p}>" for p in data["required_parameters"]))
    elif command == "render":
        print(f"template:   {data['template_id']} ({data['template_name']})")
        print("rendered command (for operator review — never executed by this CLI):")
        for line in data["rendered_command"].splitlines():
            print(f"  {line}")
        if data["substitutions"]:
            print("substitutions: " + ", ".join(f"{{{s['placeholder']}}}={s['value']}" for s in data["substitutions"]))
        for w in data["warnings"]:
            print(f"warning: {w}")
    elif command == "listeners":
        for l in data:
            print(f"{l['id']:28s} | {l['name']:26s} | placeholders: {', '.join(l['placeholders']) or 'none'}")
    elif command == "doctor":
        print(f"overall:    {'ok' if data['overall'] else 'problems found'}")
        for name, status in data["checks"].items():
            print(f"{name:22s} {status.get('status', '?')}")
            for issue in status.get("issues", []):
                print(f"  - {issue}")
    elif command.startswith("catalog"):
        for key, val in data.items():
            print(f"{key}: {val}")
    elif command.startswith("config"):
        for key, val in data.items():
            print(f"{key}: {val}")
    elif command == "version":
        print(f"revshellcli {data['version']}")
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False))
