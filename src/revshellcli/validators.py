"""Input validation: IP literals, ports, shell names, scope ids, rendered text.

All functions raise ValidationError with structured details. Values are
validated BEFORE any substitution so the renderer never inserts unsafe text.
"""
from __future__ import annotations

import ipaddress
import re

from .errors import ValidationError

_SCOPE_ID_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*$")
_SHELL_RE = re.compile(r"^[A-Za-z0-9_./-]{1,64}$")
# characters that must never appear in a substituted value
_BAD_VALUE_RE = re.compile(r"[;&|`$()<>\\\"'\n\r{}#]")


def validate_ip(value: str) -> str:
    """Strict IPv4/IPv6 literal (hostnames are rejected)."""
    try:
        addr = ipaddress.ip_address(value)
    except ValueError:
        raise ValidationError(
            f"invalid IP address literal: {value!r} (IPv4 or IPv6 required; hostnames are not accepted)",
            {"field": "ip"}) from None
    return str(addr)


def validate_port(value) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"invalid port: {value!r} (integer required)", {"field": "port"}) from None
    if not 1 <= port <= 65535:
        raise ValidationError(f"port out of range: {port} (1-65535 expected)", {"field": "port"})
    return port


def validate_shell_name(value: str) -> str:
    if not _SHELL_RE.match(value or ""):
        raise ValidationError(
            "invalid shell name: shell names must match [A-Za-z0-9_./-]{1,64}", {"field": "shell"})
    return value


def validate_parameter_name(value: str) -> str:
    if not re.fullmatch(r"[a-z0-9_-]{1,64}", value or ""):
        raise ValidationError(f"invalid parameter name: {value!r}", {"field": "name"})
    return value


def validate_scope_id(value: str) -> str:
    if not _SCOPE_ID_RE.match(value or ""):
        raise ValidationError(
            "invalid scope id: scope ids must match [a-z0-9-] (lowercase, hyphenated)", {"field": "scope"})
    return value


def validate_host_entry(value: str) -> str:
    """An allowed_hosts entry: IP literal or CIDR network."""
    try:
        if "/" in value:
            return str(ipaddress.ip_network(value, strict=False))
        return str(ipaddress.ip_address(value))
    except ValueError:
        raise ValidationError(
            f"invalid allowed_hosts entry: {value!r} (IP literal or CIDR expected)",
            {"field": "allowed_hosts"}) from None


def validate_rendered_text(rendered: str, parameter_tokens) -> str:
    """Final safety gate on rendered output. Output is never executed."""
    for token in parameter_tokens:
        if "{" + token + "}" in rendered:
            raise ValidationError(f"rendered output left placeholder {{{token}}} unfilled",
                                  {"field": "rendered"})
    if len(rendered) > 100_000:
        raise ValidationError("rendered output exceeds 100000 characters", {"field": "rendered"})
    return rendered
