"""End-to-end CLI: exit codes, JSON envelope, human text, listeners, doctor."""
import json

import pytest

from revshellcli.cli import main


def parse(capsys):
    return json.loads(capsys.readouterr().out)


def test_version(capsys):
    assert main(["version", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["data"]["version"] == "0.1.0"


def test_listeners(capsys):
    assert main(["listeners", "--format", "json"]) == 0
    body = parse(capsys)
    assert len(body["data"]) == 17
    assert body["data"][0]["placeholders"] == ["port"]


def test_info_exit0_and_exit4(capsys):
    assert main(["info", "bash-i", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["data"]["id"] == "bash-i"
    assert main(["info", "nope", "--format", "json"]) == 4
    body = parse(capsys)
    assert body["ok"] is False
    assert body["error"]["code"] == "template_not_found"
    assert body["error"]["exit_code"] == 4


def test_render_exit_codes(capsys):
    assert main(["render", "bash-i", "--ip", "192.0.2.1", "--port", "4444",
                 "--shell", "bash", "--format", "json"]) == 0
    parse(capsys)
    assert main(["render", "bash-i", "--ip", "bad", "--port", "0", "--format", "json"]) == 3
    body = parse(capsys)
    assert body["error"]["code"] == "validation_error"
    assert main(["render", "nope", "--ip", "192.0.2.1", "--port", "4444",
                 "--shell", "bash", "--format", "json"]) == 4
    parse(capsys)


def test_text_mode_error_on_stderr(capsys):
    assert main(["info", "nope"]) == 4
    cap = capsys.readouterr()
    assert cap.out == ""
    assert "error [template_not_found]" in cap.err


def test_usage_error_exit2():
    with pytest.raises(SystemExit) as exc:
        main(["bogus-command"])
    assert exc.value.code == 2


def test_catalog_subcommands(capsys):
    assert main(["catalog", "status", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["data"]["templates"] == 135
    assert main(["catalog", "validate", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["data"]["valid"] is True
    assert main(["catalog", "stats", "--format", "json"]) == 0
    body = parse(capsys)
    assert sum(body["data"]["by_category"].values()) == 135


def test_doctor_missing_config_degraded(capsys, monkeypatch, tmp_path):
    monkeypatch.setenv("REVSHELLCLI_CONFIG", str(tmp_path / "cfg.json"))
    assert main(["doctor", "--format", "json"]) == 0
    body = parse(capsys)
    assert body["data"]["checks"]["config"]["status"] == "missing"
    assert body["data"]["overall"] == "degraded"


def test_global_format_before_subcommand(capsys):
    assert main(["--format", "json", "version"]) == 0
    parse(capsys)
