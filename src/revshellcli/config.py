"""Local configuration: explicit opt-in agent mode, scopes, capability flags.

Config lives at ~/.config/revshellcli/config.json (override with the
REVSHELLCLI_CONFIG environment variable). Nothing is enabled by default;
config init writes a documented, disabled configuration file.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .errors import ConfigError
from .validators import validate_host_entry, validate_scope_id

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "revshellcli" / "config.json"

DEFAULT_CONFIG = {
    "version": 1,
    "agent_mode": {
        "enabled": False,
        "testing_context": {
            "approved": False,
            "scope": None,
            "approval_reference": None,
        },
        "allowed_operations": ["list", "search", "info", "render", "listeners", "doctor"],
    },
    "rendering": {"allow_rendering": True},
    "delivery": {"enabled": False, "auto_execute": False, "remote_listener": False},
    "scopes": [],
}


def config_path() -> Path:
    return Path(os.environ.get("REVSHELLCLI_CONFIG", DEFAULT_CONFIG_PATH))


def load_config(required: bool = True) -> dict | None:
    path = config_path()
    if not path.exists():
        if required:
            raise ConfigError(f"configuration file not found: {path} (run 'revshellcli config init')")
        return None
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"configuration file is not valid JSON: {path}: {exc}") from None
    issues = validate_config(cfg)
    if issues:
        raise ConfigError("configuration file failed validation", {"path": str(path), "issues": issues})
    return cfg


def write_config(cfg: dict) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return path


def validate_config(cfg) -> list:
    issues = []
    if not isinstance(cfg, dict):
        return ["configuration must be a JSON object"]
    am = cfg.get("agent_mode")
    if not isinstance(am, dict):
        issues.append("agent_mode must be an object")
    else:
        if not isinstance(am.get("enabled"), bool):
            issues.append("agent_mode.enabled must be a boolean")
        tc = am.get("testing_context")
        if not isinstance(tc, dict):
            issues.append("agent_mode.testing_context must be an object")
        else:
            if not isinstance(tc.get("approved"), bool):
                issues.append("agent_mode.testing_context.approved must be a boolean")
            if tc.get("scope") is not None:
                try:
                    validate_scope_id(tc["scope"])
                except Exception as exc:
                    issues.append(f"agent_mode.testing_context.scope: {exc}")
    rend = cfg.get("rendering")
    if not isinstance(rend, dict) or not isinstance(rend.get("allow_rendering"), bool):
        issues.append("rendering.allow_rendering must be a boolean")
    delivery = cfg.get("delivery")
    if not isinstance(delivery, dict):
        issues.append("delivery must be an object")
    else:
        for key in ("enabled", "auto_execute", "remote_listener"):
            if not isinstance(delivery.get(key), bool):
                issues.append(f"delivery.{key} must be a boolean")
        if delivery.get("enabled") or delivery.get("auto_execute") or delivery.get("remote_listener"):
            issues.append("delivery capabilities are not supported by this CLI and must remain false")
    scopes = cfg.get("scopes")
    if not isinstance(scopes, list):
        issues.append("scopes must be a list")
    else:
        seen = set()
        for s in scopes:
            if not isinstance(s, dict) or not {"id", "name", "allowed_hosts"} <= set(s):
                issues.append("each scope needs id, name, allowed_hosts")
                continue
            try:
                validate_scope_id(s["id"])
            except Exception as exc:
                issues.append(str(exc))
            if s["id"] in seen:
                issues.append(f"duplicate scope id: {s['id']}")
            seen.add(s["id"])
            hosts = s["allowed_hosts"]
            if not isinstance(hosts, list) or not hosts:
                issues.append(f"scope {s['id']}: allowed_hosts must be a non-empty list")
            else:
                for h in hosts:
                    try:
                        validate_host_entry(h)
                    except Exception as exc:
                        issues.append(f"scope {s['id']}: {exc}")
    return issues


def get_scope(cfg: dict, scope_id: str) -> dict:
    for s in cfg.get("scopes", []):
        if s["id"] == scope_id:
            return s
    raise ConfigError(f"scope not found in configuration: {scope_id!r}",
                      {"hint": "add it with 'revshellcli config scope add --id ... --name ... --allowed-hosts ...'"})


def ip_in_scope(scope: dict, ip: str) -> bool:
    import ipaddress
    addr = ipaddress.ip_address(ip)
    for entry in scope["allowed_hosts"]:
        if "/" in entry:
            if addr in ipaddress.ip_network(entry, strict=False):
                return True
        elif addr == ipaddress.ip_address(entry):
            return True
    return False
