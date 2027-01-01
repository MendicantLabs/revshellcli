"""Rendering: substitution, determinism, unfilled placeholders, no execution."""
import json

import pytest

from revshellcli.cli import main
from revshellcli.catalog import get_template, load_catalog
from revshellcli.renderer import render_template


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


def test_render_bash(catalog):
    t = get_template(catalog, "bash-i")
    out = render_template(t, {"ip": "192.0.2.1", "port": 4444, "shell": "bash"})
    assert out["template_id"] == "bash-i"
    assert "192.0.2.1" in out["rendered_command"] and "4444" in out["rendered_command"]
    assert "{" not in out["rendered_command"].replace("{0}", "")  # all tokens substituted


def test_render_deterministic(catalog):
    t = get_template(catalog, "nc-e-bind")
    a = render_template(t, {"port": 4444})
    b = render_template(t, {"port": 4444})
    assert a == b


def test_render_multiline_template(catalog):
    # php-ivan-sincek is a multi-line PHP script template with literal {0}
    t = get_template(catalog, "php-ivan-sincek")
    out = render_template(t, {"ip": "192.0.2.1", "port": "4444",
                              "shell": "bash", "name": "test"})
    assert "\n" in out["rendered_command"]
    assert "{ip}" not in out["rendered_command"]
    assert "{name}" not in out["rendered_command"]


def test_literal_brace_tokens_preserved(catalog):
    # powershell-2 contains a literal {0} (PowerShell format placeholder), which
    # must NOT be treated as a CLI parameter.
    t = get_template(catalog, "powershell-2")
    assert "0" not in t["placeholders"]
    out = render_template(t, {"ip": "192.0.2.1", "port": "4444"})
    assert "{0}" in out["rendered_command"]
    assert "{ip}" not in out["rendered_command"]


def test_render_never_executes(catalog, capsys):
    out = render_template(get_template(catalog, "bash-i"),
                          {"ip": "192.0.2.1", "port": 4444, "shell": "bash"})
    code = main(["render", "bash-i", "--ip", "192.0.2.1", "--port", "4444",
                 "--shell", "bash", "--format", "json"])
    assert code == 0
    body = json.loads(capsys.readouterr().out)
    assert body["meta"]["execution"] is False
    assert body["data"]["rendered_command"] == out["rendered_command"]
