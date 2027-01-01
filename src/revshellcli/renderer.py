"""Template rendering: substitution into catalog command text, for review only.

Rendering is pure string substitution — it does not execute, transmit, or
persist the result. Callers print or store it themselves.
"""
from __future__ import annotations

from .errors import ValidationError
from .validators import (validate_ip, validate_port, validate_rendered_text,
                         validate_shell_name, validate_parameter_name)

# catalog placeholder token -> CLI option name / validator
_TOKEN_FLAGS = {
    "ip": ("ip", validate_ip),
    "port": ("port", validate_port),
    "shell": ("shell", validate_shell_name),
    "name": ("name", validate_parameter_name),
}


def render_template(template: dict, values: dict) -> dict:
    """Render one template. values: {token: raw input}. Returns result dict."""
    tokens = template["placeholders"]
    resolved = {}
    errors = []
    for token in tokens:
        flag, validator = _TOKEN_FLAGS.get(token, (token, None))
        raw = values.get(flag)
        if raw is None:
            errors.append(f"missing required parameter --{flag} for placeholder {{{token}}}")
            continue
        if validator is None:
            errors.append(f"unsupported placeholder token: {{{token}}}")
            continue
        try:
            resolved[token] = validator(raw)
        except ValidationError as exc:
            errors.append(exc.message)
    if errors:
        raise ValidationError("render input failed validation", {"issues": errors})

    rendered = template["command"]
    substitutions = []
    for token, value in resolved.items():
        rendered = rendered.replace("{" + token + "}", str(value))
        substitutions.append({"placeholder": token, "value": str(value)})
    rendered = validate_rendered_text(rendered, tokens)
    return {
        "template_id": template["id"],
        "template_name": template["name"],
        "rendered_command": rendered,
        "substitutions": substitutions,
        "warnings": [],
    }
