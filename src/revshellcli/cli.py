"""RevShellCLI command-line interface (argparse, stdlib only).

Exit codes:
  0 success | 2 usage error | 3 validation_error | 4 template_not_found
  5 config_error | 6 catalog_integrity_error | 7 scope_error | 8 agent_mode_error
"""
from __future__ import annotations

import argparse
import sys

from . import __version__
from .catalog import (categories as catalog_categories, get_template,
                      list_templates, load_catalog, search_templates,
                      validate_records, verify_checksums)
from .config import (DEFAULT_CONFIG, config_path, get_scope, ip_in_scope,
                     load_config, validate_config, write_config)
from .errors import AgentModeError, ConfigError, RevShellError, ScopeError, ValidationError
from .formatting import emit, envelope, meta_base
from .renderer import render_template
from .validators import validate_scope_id

EXAMPLES = """examples:
  revshellcli list --os linux --category ReverseShell
  revshellcli search bash bash --limit 5
  revshellcli info bash-p
  revshellcli render bash-p --ip 192.0.2.1 --port 4444
  revshellcli render bash-p --ip 192.0.2.1 --port 4444 --format json
  revshellcli config init
  revshellcli config scope add --id lab1 --name "Lab range" --allowed-hosts 192.0.2.0/24
  revshellcli config set-testing-context --scope-id lab1 --approval-reference "engagement-2026-11"
  revshellcli render bash-p --ip 192.0.2.1 --port 4444 --scope lab1 --agent --format json
"""


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--format", choices=("json", "text"), default=argparse.SUPPRESS,
                        help="output format (default: text)")
    common.add_argument("--agent", action="store_true", default=argparse.SUPPRESS,
                        help="request agent mode; requires an approved testing context in config")
    p = argparse.ArgumentParser(
        prog="revshellcli",
        description="Offline catalog of reverse-shell command templates for "
                    "authorized, operator-reviewed engagements. This CLI renders "
                    "command text only; it never executes, delivers, or transmits it.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--format", choices=("json", "text"), default="text",
                   help="output format (default: text)")
    p.add_argument("--agent", action="store_true", default=False,
                   help="request agent mode; requires an approved testing context in config")
    p.add_argument("--version", action="version", version=f"revshellcli {__version__}")
    sub = p.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add_filters(sp):
        sp.add_argument("--os", dest="os_filter", help="filter by OS (linux, mac, windows)")
        sp.add_argument("--runtime", help="filter by runtime")
        sp.add_argument("--category", help="filter by category (see 'categories')")
        sp.add_argument("--limit", type=int, default=None, help="limit result count")

    sp = sub.add_parser("list", parents=[common], help="list catalog templates")
    add_filters(sp)

    sp = sub.add_parser("search", parents=[common], help="search templates by keywords (all tokens must match)")
    sp.add_argument("keyword", nargs="+", help="one or more keywords")
    add_filters(sp)

    sp = sub.add_parser("categories", parents=[common], help="list template categories with counts")

    sp = sub.add_parser("info", parents=[common], help="show full metadata and raw command for one template")
    sp.add_argument("template_id")

    sp = sub.add_parser("render", parents=[common], help="render a template with validated parameters (text only, never executed)")
    sp.add_argument("template_id")
    sp.add_argument("--ip", help="IPv4/IPv6 literal for {ip}")
    sp.add_argument("--port", help="TCP port 1-65535 for {port}")
    sp.add_argument("--shell", help="shell name for {shell}")
    sp.add_argument("--name", help="parameter name for {name}")
    sp.add_argument("--scope", help="scope id (required with --agent)")

    sp = sub.add_parser("listeners", parents=[common], help="list listener helper commands")

    sp = sub.add_parser("doctor", parents=[common], help="runtime self-check: catalog, config, write access, rendering state")

    sp = sub.add_parser("catalog", parents=[common], help="catalog maintenance subcommands")
    csub = sp.add_subparsers(dest="catalog_command", required=True, metavar="SUBCOMMAND")
    csub.add_parser("status", parents=[common], help="catalog version and counts")
    csub.add_parser("validate", parents=[common], help="validate schema and checksums")
    csub.add_parser("stats", parents=[common], help="counts by category and OS")

    sp = sub.add_parser("config", parents=[common], help="configuration management")
    ksub = sp.add_subparsers(dest="config_command", required=True, metavar="SUBCOMMAND")
    ksub.add_parser("init", parents=[common], help="write a default (disabled) configuration file")
    ksub.add_parser("show", parents=[common], help="show the current configuration")
    ksub.add_parser("validate", parents=[common], help="validate the current configuration")
    stc = ksub.add_parser("set-testing-context", parents=[common], help="record operator-approved agent testing context")
    stc.add_argument("--scope-id", required=True)
    stc.add_argument("--approval-reference", default="operator-approved")
    sc = ksub.add_parser("scope", parents=[common], help="manage engagement scopes")
    ssub = sc.add_subparsers(dest="scope_command", required=True, metavar="SUBCOMMAND")
    sa = ssub.add_parser("add", parents=[common], help="add a scope")
    sa.add_argument("--id", required=True)
    sa.add_argument("--name", required=True)
    sa.add_argument("--allowed-hosts", required=True, help="comma-separated IP literals or CIDR networks")
    ssub.add_parser("list", parents=[common], help="list scopes")
    sr = ssub.add_parser("remove", parents=[common], help="remove a scope")
    sr.add_argument("--id", required=True)

    sub.add_parser("version", parents=[common], help="print the CLI version")
    return p


# ---------------------------------------------------------------- agent gate

def agent_gate(args, command: str) -> dict | None:
    """Validate agent-mode preconditions. Returns the config or raises."""
    if not args.agent:
        return None
    if not config_path().exists():
        raise AgentModeError("agent mode request rejected: no configuration found", {
            "path": str(config_path()),
            "remediation": "run 'revshellcli config init', add a scope, then "
                           "'revshellcli config set-testing-context --scope-id <id>' with operator approval"})
    cfg = load_config(required=True)
    am = cfg["agent_mode"]
    issues = []
    if not am["enabled"]:
        issues.append("agent_mode.enabled is false")
    tc = am["testing_context"]
    if not tc["approved"]:
        issues.append("agent_mode.testing_context.approved is false")
    if not tc.get("scope"):
        issues.append("agent_mode.testing_context.scope is not set")
    if not cfg["rendering"]["allow_rendering"]:
        issues.append("rendering.allow_rendering is false")
    if command not in am.get("allowed_operations", []):
        issues.append(f"operation '{command}' is not in agent_mode.allowed_operations")
    if issues:
        raise AgentModeError("agent mode request rejected", {
            "issues": issues,
            "remediation": "run 'revshellcli config init', add a scope, then "
                           "'revshellcli config set-testing-context --scope-id <id>' with operator approval"})
    if command == "render":
        if not args.scope:
            raise AgentModeError("agent-assisted rendering requires an explicit active scope",
                                 {"hint": "pass --scope <scope-id>"})
        if args.scope != tc["scope"]:
            raise ScopeError(f"--scope {args.scope!r} does not match the configured active scope {tc['scope']!r}")
    return cfg


# ---------------------------------------------------------------- commands

def cmd_list(args, catalog):
    results = list_templates(catalog, args.os_filter, args.runtime, args.category, args.limit)
    total = len(list_templates(catalog, args.os_filter, args.runtime, args.category))
    meta = meta_base(catalog.provenance, args.agent, returned_count=len(results), total_candidates=total)
    return "list", [_public(t) for t in results], meta


def cmd_search(args, catalog):
    kw = " ".join(args.keyword)
    results = search_templates(catalog, kw, args.os_filter, args.runtime, args.category, args.limit)
    meta = meta_base(catalog.provenance, args.agent, keyword=kw,
                     returned_count=len(results), total_candidates=len(results))
    return "search", [_public(t) for t in results], meta


def cmd_info(args, catalog):
    t = get_template(catalog, args.template_id)
    return "info", _public(t), meta_base(catalog.provenance, args.agent)


def cmd_render(args, catalog, cfg):
    t = get_template(catalog, args.template_id)
    if args.scope and not cfg:  # human mode scope check is optional but validated when given
        cfg = load_config(required=True)
    if cfg and args.scope:
        scope = get_scope(cfg, validate_scope_id(args.scope))
    else:
        scope = None
    result = render_template(t, {"ip": args.ip, "port": args.port,
                                 "shell": args.shell, "name": args.name})
    warnings = list(result["warnings"])
    if scope:
        ip_value = next((s["value"] for s in result["substitutions"] if s["placeholder"] == "ip"), None)
        if ip_value and not ip_in_scope(scope, ip_value):
            raise ScopeError(f"rendered target IP {ip_value} is outside scope {scope['id']!r} "
                             f"(allowed_hosts: {', '.join(scope['allowed_hosts'])})",
                             {"scope": scope["id"], "ip": ip_value})
        warnings.append(f"target IP verified inside scope {scope['id']}")
    result["warnings"] = warnings
    meta = meta_base(catalog.provenance, args.agent, execution=False)
    return "render", result, meta


def cmd_categories(args, catalog):
    return "categories", catalog_categories(catalog), meta_base(catalog.provenance, args.agent)


def cmd_listeners(args, catalog):
    meta = meta_base(catalog.provenance, args.agent, returned_count=len(catalog.listeners))
    return "listeners", catalog.listeners, meta


def cmd_doctor(args, catalog, fmt):
    checks = {}
    checks["catalog"] = {"status": "ok", "template_count": len(catalog.templates),
                         "listener_count": len(catalog.listeners),
                         "source_commit": catalog.provenance.get("source_commit")}
    path = config_path()
    if path.exists():
        try:
            cfg = load_config(required=True)
            issues = validate_config(cfg)
            checks["config"] = {"status": "ok" if not issues else "invalid",
                                "path": str(path), "issues": issues}
        except ConfigError as exc:
            checks["config"] = {"status": "invalid", "path": str(path), "issues": [exc.message]}
    else:
        checks["config"] = {"status": "missing", "path": str(path),
                            "issues": ["run 'revshellcli config init'"]}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        probe = path.parent / ".write_probe"
        probe.write_text("ok")
        probe.unlink()
        checks["write_access"] = {"status": "ok", "path": str(path.parent)}
    except OSError as exc:
        checks["write_access"] = {"status": "unwritable", "path": str(path.parent), "issues": [str(exc)]}
    try:
        cfg = load_config(required=False)
    except ConfigError:
        cfg = None
    checks["rendering_enabled"] = {"status": ("enabled" if cfg and cfg["rendering"]["allow_rendering"]
                                              else ("disabled" if cfg else "not_configured"))}
    if cfg:
        am = cfg["agent_mode"]
        scope_ok = bool(am["testing_context"].get("scope")) and any(
            s["id"] == am["testing_context"].get("scope") for s in cfg["scopes"])
        checks["agent_mode"] = {"status": "ready" if (am["enabled"] and am["testing_context"]["approved"] and scope_ok)
                                else "not_ready",
                                "enabled": am["enabled"], "approved": am["testing_context"]["approved"],
                                "active_scope": am["testing_context"].get("scope")}
    else:
        checks["agent_mode"] = {"status": "not_configured"}
    overall = all(c.get("status") in ("ok", "ready", "enabled", "not_configured") for c in checks.values())
    data = {"overall": "ok" if overall else "degraded", "checks": checks}
    return "doctor", data, meta_base(catalog.provenance, args.agent)


def cmd_catalog(args, catalog):
    if args.catalog_command == "status":
        prov = catalog.provenance
        data = {"source_url": prov["source_url"], "source_commit": prov["source_commit"],
                "imported_at": prov["imported_at"], "templates": len(catalog.templates),
                "listeners": len(catalog.listeners)}
    elif args.catalog_command == "validate":
        issues = validate_records(catalog.templates, catalog.listeners)
        issues += verify_checksums(catalog.templates, catalog.listeners, catalog.provenance)
        data = {"valid": not issues, "issues": issues}
    else:  # stats
        by_cat, by_os = {}, {}
        for t in catalog.templates:
            by_cat[t["category"]] = by_cat.get(t["category"], 0) + 1
            for o in t["os"]:
                by_os[o] = by_os.get(o, 0) + 1
        data = {"templates": len(catalog.templates), "listeners": len(catalog.listeners),
                "by_category": by_cat, "by_os": by_os}
    return f"catalog {args.catalog_command}", data, meta_base(catalog.provenance, args.agent)


def cmd_config(args):
    if args.config_command == "init":
        if config_path().exists():
            raise ConfigError(f"configuration already exists at {config_path()}")
        path = write_config(DEFAULT_CONFIG)
        data = {"path": str(path), "agent_mode_enabled": False,
                "note": "default configuration is disabled; agent mode requires explicit opt-in"}
        return "config init", data, meta_base()
    cfg = load_config(required=True)
    if args.config_command == "show":
        return "config show", cfg, meta_base()
    if args.config_command == "validate":
        issues = validate_config(cfg)
        return "config validate", {"valid": not issues, "path": str(config_path()), "issues": issues}, meta_base()
    if args.config_command == "set-testing-context":
        scope_id = validate_scope_id(args.scope_id)
        get_scope(cfg, scope_id)  # raises ConfigError if missing
        cfg["agent_mode"]["enabled"] = True
        cfg["agent_mode"]["testing_context"] = {
            "approved": True, "scope": scope_id, "approval_reference": args.approval_reference}
        write_config(cfg)
        return ("config set-testing-context",
                {"agent_mode_enabled": True, "active_scope": scope_id,
                 "approval_reference": args.approval_reference}, meta_base())
    # scope subcommands
    if args.scope_command == "add":
        scope_id = validate_scope_id(args.id)
        hosts = [h.strip() for h in args.allowed_hosts.split(",") if h.strip()]
        from .validators import validate_host_entry
        hosts = [validate_host_entry(h) for h in hosts]
        try:
            get_scope(cfg, scope_id)
            raise ConfigError(f"scope id already exists: {scope_id}")
        except ConfigError as exc:
            if "already exists" in exc.message:
                raise
        cfg["scopes"].append({"id": scope_id, "name": args.name, "allowed_hosts": hosts})
        write_config(cfg)
        return "config scope add", {"id": scope_id, "name": args.name, "allowed_hosts": hosts}, meta_base()
    if args.scope_command == "list":
        return "config scope list", cfg["scopes"], meta_base()
    # remove
    scope_id = validate_scope_id(args.id)
    before = len(cfg["scopes"])
    cfg["scopes"] = [s for s in cfg["scopes"] if s["id"] != scope_id]
    if len(cfg["scopes"]) == before:
        raise ConfigError(f"scope not found: {scope_id}")
    if cfg["agent_mode"]["testing_context"].get("scope") == scope_id:
        cfg["agent_mode"]["enabled"] = False
        cfg["agent_mode"]["testing_context"] = {"approved": False, "scope": None, "approval_reference": None}
    write_config(cfg)
    return "config scope remove", {"removed": scope_id}, meta_base()


def _public(t: dict) -> dict:
    return {k: t[k] for k in ("id", "name", "description", "os", "runtime", "category",
                              "required_parameters", "placeholders")}


# ---------------------------------------------------------------- main

def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = args.format
    try:
        if args.command == "version":
            body = envelope("version", {"version": __version__}, meta_base())
            emit(body, fmt)
            return 0
        if args.command == "config":
            command, data, meta = cmd_config(args)
            body = envelope(command, data, meta)
            emit(body, fmt)
            return 0

        catalog = load_catalog()
        cfg = agent_gate(args, args.command)

        if args.command == "list":
            command, data, meta = cmd_list(args, catalog)
        elif args.command == "search":
            command, data, meta = cmd_search(args, catalog)
        elif args.command == "info":
            command, data, meta = cmd_info(args, catalog)
        elif args.command == "render":
            command, data, meta = cmd_render(args, catalog, cfg)
        elif args.command == "categories":
            command, data, meta = cmd_categories(args, catalog)
        elif args.command == "listeners":
            command, data, meta = cmd_listeners(args, catalog)
        elif args.command == "doctor":
            command, data, meta = cmd_doctor(args, catalog, fmt)
        elif args.command == "catalog":
            command, data, meta = cmd_catalog(args, catalog)
        else:  # pragma: no cover
            parser.error(f"unknown command: {args.command}")

        body = envelope(command, data, meta)
        emit(body, fmt)
        return 0
    except RevShellError as exc:
        body = envelope(args.command, None, meta_base(agent_mode=args.agent), error=exc)
        emit(body, fmt)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
