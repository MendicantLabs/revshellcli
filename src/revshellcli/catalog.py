"""Bundled catalog loading, integrity checks, listing and search.

The catalog is normalized upstream data shipped inside the package
(src/revshellcli/data/*.json); no network access is ever performed.
"""
from __future__ import annotations

import hashlib
import importlib.resources as resources
import json
import re
from dataclasses import dataclass

from .errors import CatalogError, TemplateNotFoundError

_ID_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*$")
_FIELDS = {"id", "name", "description", "command", "os", "runtime", "category",
           "required_parameters", "placeholders", "upstream"}


@dataclass
class Catalog:
    templates: list
    listeners: list
    provenance: dict


def _read_json(name: str):
    try:
        text = resources.files("revshellcli.data").joinpath(name).read_text(encoding="utf-8")
        return json.loads(text)
    except FileNotFoundError as exc:
        raise CatalogError(f"bundled catalog file missing: {name}") from exc
    except json.JSONDecodeError as exc:
        raise CatalogError(f"bundled catalog file corrupt: {name}: {exc}") from exc


def load_catalog() -> Catalog:
    templates = _read_json("templates.json")
    listeners = _read_json("listeners.json")
    provenance = _read_json("provenance.json")
    issues = validate_records(templates, listeners)
    issues += verify_checksums(templates, listeners, provenance)
    if issues:
        raise CatalogError("catalog integrity check failed", {"issues": issues})
    return Catalog(templates, listeners, provenance)


def validate_records(templates, listeners) -> list:
    issues = []
    seen = set()
    for t in templates:
        if not isinstance(t, dict) or not _FIELDS.issubset(t.keys()):
            issues.append(f"template record malformed: {t.get('id', '?')}")
            continue
        if not _ID_RE.match(t["id"]):
            issues.append(f"invalid template id: {t['id']!r}")
        if t["id"] in seen:
            issues.append(f"duplicate template id: {t['id']}")
        seen.add(t["id"])
        if not str(t["command"]).strip():
            issues.append(f"empty command for template: {t['id']}")
        if not isinstance(t["placeholders"], list):
            issues.append(f"placeholders must be a list: {t['id']}")
    seen_l = set()
    for l in listeners:
        if not isinstance(l, dict) or not {"id", "name", "command", "placeholders"} <= l.keys():
            issues.append(f"listener record malformed: {l.get('id', '?')}")
            continue
        if not _ID_RE.match(l["id"]):
            issues.append(f"invalid listener id: {l['id']!r}")
        if l["id"] in seen_l:
            issues.append(f"duplicate listener id: {l['id']}")
        seen_l.add(l["id"])
        if not str(l["command"]).strip():
            issues.append(f"empty command for listener: {l['id']}")
    return issues


def _canonical_checksum(records) -> str:
    return hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()


def verify_checksums(templates, listeners, provenance) -> list:
    issues = []
    expected = provenance.get("checksums", {})
    for name, records in (("templates_sha256", templates), ("listeners_sha256", listeners)):
        want = expected.get(name)
        got = _canonical_checksum(records)
        if not want:
            issues.append(f"provenance missing checksum: {name}")
        elif want != got:
            issues.append(f"checksum mismatch for {name}: provenance={want} actual={got}")
    return issues


def _matches_filters(t, os_=None, runtime=None, category=None):
    if os_ and os_.lower() not in [o.lower() for o in t["os"]]:
        return False
    if runtime and (t.get("runtime") or "").lower() != runtime.lower():
        return False
    if category and t["category"].lower() != category.lower():
        return False
    return True


def _haystack(t) -> str:
    return " ".join([t["id"], t["name"], t["description"], t["command"],
                     " ".join(t["os"]), t["category"]]).lower()


def list_templates(catalog, os_=None, runtime=None, category=None, limit=None):
    out = [t for t in catalog.templates if _matches_filters(t, os_, runtime, category)]
    return out[:limit] if limit else out


def search_templates(catalog, keyword, os_=None, runtime=None, category=None, limit=None):
    tokens = [tok.lower() for tok in keyword.split() if tok]
    out = []
    for t in catalog.templates:
        if not _matches_filters(t, os_, runtime, category):
            continue
        hay = _haystack(t)
        if all(tok in hay for tok in tokens):
            out.append(t)
    return out[:limit] if limit else out


def get_template(catalog, template_id):
    for t in catalog.templates:
        if t["id"] == template_id:
            return t
    raise TemplateNotFoundError(f"template not found: {template_id!r}",
                                {"hint": "use 'revshellcli list' or 'revshellcli search KEYWORD'"})


def categories(catalog):
    cats = {}
    for t in catalog.templates:
        cats[t["category"]] = cats.get(t["category"], 0) + 1
    return [{"category": k, "template_count": v} for k, v in sorted(cats.items())]
