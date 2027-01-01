#!/usr/bin/env python3
"""Validate the bundled catalog: schema rules and provenance checksums.

Exit codes: 0 valid, 6 catalog_integrity_error (issues printed).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from revshellcli.catalog import _read_json, validate_records, verify_checksums  # noqa: E402


def main() -> int:
    templates = _read_json("templates.json")
    listeners = _read_json("listeners.json")
    provenance = _read_json("provenance.json")
    issues = validate_records(templates, listeners)
    issues += verify_checksums(templates, listeners, provenance)
    if issues:
        print("catalog INVALID:")
        for issue in issues:
            print(f"  - {issue}")
        return 6
    print(f"catalog OK: {len(templates)} templates, {len(listeners)} listeners, "
          f"provenance commit {provenance.get('source_commit', '?')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
