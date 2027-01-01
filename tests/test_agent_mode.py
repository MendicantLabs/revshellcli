"""Agent mode gating, config lifecycle, scope enforcement (PRD §7.5.11)."""
import json

import pytest

from revshellcli.cli import main


@pytest.fixture()
def cfg_path(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    monkeypatch.setenv("REVSHELLCLI_CONFIG", str(path))
    return path


def parse(capsys):
    return json.loads(capsys.readouterr().out)


def approve(cfg_path, capsys):
    assert main(["config", "init"]) == 0
    capsys.readouterr()
    assert main(["config", "scope", "add", "--id", "lab1", "--name", "Lab",
                 "--allowed-hosts", "192.0.2.0/24,198.51.100.7"]) == 0
    capsys.readouterr()
    assert main(["config", "set-testing-context", "--scope-id", "lab1",
                 "--approval-reference", "test-approval"]) == 0
    capsys.readouterr()


def test_config_defaults_disabled(cfg_path, capsys):
    assert main(["config", "init", "--format", "json"]) == 0
    capsys.readouterr()
    assert main(["config", "show", "--format", "json"]) == 0
    cfg = parse(capsys)["data"]
    assert cfg["agent_mode"]["enabled"] is False
    assert cfg["agent_mode"]["testing_context"]["approved"] is False
    assert cfg["delivery"]["enabled"] is False
    assert cfg["delivery"]["auto_execute"] is False
    assert cfg["delivery"]["remote_listener"] is False
    assert cfg["rendering"]["allow_rendering"] is True


def test_config_missing_exit5(cfg_path, capsys):
    assert main(["config", "show", "--format", "json"]) == 5
    body = parse(capsys)
    assert body["error"]["code"] == "config_error"


def test_agent_without_config_exit8(cfg_path, capsys):
    assert main(["list", "--agent", "--format", "json"]) == 8
    body = parse(capsys)
    assert body["error"]["code"] == "agent_mode_error"


def test_agent_disabled_after_init_exit8(cfg_path, capsys):
    main(["config", "init"])
    capsys.readouterr()
    assert main(["list", "--agent", "--format", "json"]) == 8
    body = parse(capsys)
    assert "agent_mode.enabled is false" in body["error"]["details"]["issues"][0]


def test_agent_ready_after_approval(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["list", "--agent", "--limit", "1", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["meta"]["agent_mode"] is True


def test_agent_render_requires_scope(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["render", "bash-i", "--ip", "192.0.2.1", "--port", "4444",
                 "--shell", "bash", "--agent", "--format", "json"]) == 8
    body = parse(capsys)
    assert body["error"]["code"] == "agent_mode_error"


def test_agent_render_scope_mismatch_exit7(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["render", "bash-i", "--ip", "192.0.2.1", "--port", "4444",
                 "--shell", "bash", "--scope", "other", "--agent", "--format", "json"]) == 7
    body = parse(capsys)
    assert body["error"]["code"] == "scope_error"


def test_agent_render_in_scope_success(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["render", "bash-i", "--ip", "192.0.2.1", "--port", "4444",
                 "--shell", "bash", "--scope", "lab1", "--agent", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["meta"]["execution"] is False
    assert "192.0.2.1" in body["data"]["rendered_command"]


def test_agent_render_out_of_scope_exit7(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["render", "bash-i", "--ip", "203.0.113.9", "--port", "4444",
                 "--shell", "bash", "--scope", "lab1", "--agent", "--format", "json"]) == 7
    body = parse(capsys)
    assert body["error"]["code"] == "scope_error"


def test_scope_add_duplicate_exit5(cfg_path, capsys):
    main(["config", "init"])
    capsys.readouterr()
    assert main(["config", "scope", "add", "--id", "lab1", "--name", "A",
                 "--allowed-hosts", "192.0.2.0/24"]) == 0
    capsys.readouterr()
    assert main(["config", "scope", "add", "--id", "lab1", "--name", "B",
                 "--allowed-hosts", "198.51.100.0/24", "--format", "json"]) == 5
    parse(capsys)


def test_scope_remove_disables_agent(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["config", "scope", "remove", "--id", "lab1"]) == 0
    capsys.readouterr()
    assert main(["list", "--agent"]) == 8


def test_invalid_scope_id_exit3(cfg_path, capsys):
    main(["config", "init"])
    capsys.readouterr()
    assert main(["config", "scope", "add", "--id", "Bad ID", "--name", "x",
                 "--allowed-hosts", "192.0.2.1", "--format", "json"]) == 3
    parse(capsys)


def test_doctor_ready_after_approval(cfg_path, capsys):
    approve(cfg_path, capsys)
    assert main(["doctor", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["data"]["overall"] == "ok"
    assert body["data"]["checks"]["agent_mode"]["status"] == "ready"
