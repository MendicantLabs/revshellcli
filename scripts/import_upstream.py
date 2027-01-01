#!/usr/bin/env python3
"""Maintenance utility: import the upstream reverse-shell-generator catalog.

Reads js/data.js from a local clone of https://github.com/0dayCTF/reverse-shell-generator
(requires Node.js), normalizes the template records, validates them, and writes the
bundled catalog JSON files under src/revshellcli/data/. Reports added/removed/changed
entries compared with the existing catalog. This utility is never required for normal
CLI operation; the catalog ships bundled with the package.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "src" / "revshellcli" / "data"
SOURCE_URL = "https://github.com/0dayCTF/reverse-shell-generator"
KNOWN_OS = {"linux", "mac", "windows", "cygwin", "unix", "bsd", "php", "python", "perl", "powershell", "netcat", "node"}


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug


def load_upstream(upstream_dir: Path) -> dict:
    data_js = upstream_dir / "js" / "data.js"
    if not data_js.is_file():
        sys.exit(f"error: {data_js} not found (pass the path to a local clone of {SOURCE_URL})")
    proc = subprocess.run(
        ["node", "-e", f"const d=require({json.dumps(str(data_js))}); console.log(JSON.stringify(d.rsgData||rsgData))"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        sys.exit("error: failed to load js/data.js via Node.js (Node >=16 is required by this maintenance utility)")
    return json.loads(proc.stdout)


def upstream_commit(upstream_dir: Path) -> str:
    proc = subprocess.run(["git", "-C", str(upstream_dir), "log", "-1", "--format=%H"], capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit("error: could not read upstream commit hash (git required for imports)")
    return proc.stdout.strip()


def upstream_commit_date(upstream_dir: Path) -> str:
    proc = subprocess.run(["git", "-C", str(upstream_dir), "log", "-1", "--format=%cI"], capture_output=True, text=True)
    return proc.stdout.strip()


def normalize_template(entry: dict, index: int, used_ids: set) -> dict:
    name = entry["name"].strip()
    command = entry["command"]
    meta = list(entry.get("meta") or [])
    os_list = [m for m in meta if m.lower() in KNOWN_OS]
    categories = [m for m in meta if m.lower() not in KNOWN_OS]
    base = slugify(name)
    tid = base
    n = 2
    while tid in used_ids:
        tid = f"{base}-{n}"
        n += 1
    used_ids.add(tid)
    placeholders = re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", command)
    return {
        "id": tid,
        "name": name,
        "description": f"{name} command ({', '.join(os_list) or 'any OS'}; category: {', '.join(categories) or 'general'}; placeholders: {', '.join(placeholders) or 'none'}).",
        "command": command,
        "os": os_list,
        "runtime": None,
        "category": categories[0] if categories else "general",
        "required_parameters": placeholders,
        "placeholders": placeholders,
        "upstream": {"index": index, "name": name, "meta": meta},
    }


def normalize_listener(pair: list) -> dict:
    name, command = pair[0].strip(), pair[1]
    return {
        "id": slugify(name),
        "name": name,
        "command": command,
        "placeholders": re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", command),
    }


def main() -> int:
    upstream_dir = Path(sys.argv[1] if len(sys.argv) > 1 else REPO_ROOT / "reverse-shell-generator").resolve()
    raw = load_upstream(upstream_dir)
    commit = upstream_commit(upstream_dir)
    commit_date = upstream_commit_date(upstream_dir)

    used: set = set()
    templates = [normalize_template(e, i, used) for i, e in enumerate(raw["reverseShellCommands"])]
    listeners = [normalize_listener(l) for l in raw["listenerCommands"]]

    # validation before writing anything
    ids = [t["id"] for t in templates]
    assert len(ids) == len(set(ids)), "template id collision"
    for t in templates:
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", t["id"]), f"bad id {t['id']}"
        assert t["command"].strip(), f"empty command {t['id']}"

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    old_path = DATA_DIR / "templates.json"
    old = json.loads(old_path.read_text()) if old_path.exists() else None

    changes = {"added": [], "removed": [], "changed": []}
    if old is not None:
        old_by_id = {t["id"]: t for t in old}
        new_by_id = {t["id"]: t for t in templates}
        changes["added"] = sorted(set(new_by_id) - set(old_by_id))
        changes["removed"] = sorted(set(old_by_id) - set(new_by_id))
        for tid in set(old_by_id) & set(new_by_id):
            if old_by_id[tid]["command"] != new_by_id[tid]["command"]:
                changes["changed"].append(tid)
    changes["changed"].sort()

    provenance = {
        "source_url": SOURCE_URL,
        "source_commit": commit,
        "source_commit_date": commit_date,
        "imported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "imported_by": "scripts/import_upstream.py",
        "imported_files": ["js/data.js"],
        "template_count": len(templates),
        "listener_count": len(listeners),
        "checksums": {
            "templates_sha256": hashlib.sha256(json.dumps(templates, sort_keys=True).encode()).hexdigest(),
            "listeners_sha256": hashlib.sha256(json.dumps(listeners, sort_keys=True).encode()).hexdigest(),
        },
    }

    (DATA_DIR / "templates.json").write_text(json.dumps(templates, indent=2, ensure_ascii=False) + "\n")
    (DATA_DIR / "listeners.json").write_text(json.dumps(listeners, indent=2, ensure_ascii=False) + "\n")
    (DATA_DIR / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")

    print(json.dumps({
        "ok": True,
        "source_commit": commit,
        "templates": len(templates),
        "listeners": len(listeners),
        "changes_vs_previous": changes if old is not None else "first import",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
