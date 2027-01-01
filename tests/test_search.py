"""Search behavior: AND keyword semantics, filters, limits, JSON shape."""
import json

import pytest

from revshellcli.cli import main
from revshellcli.catalog import load_catalog, search_templates


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


def test_and_semantics(catalog):
    assert search_templates(catalog, "powershell reverse")
    assert search_templates(catalog, "powershell tcpclient")
    assert search_templates(catalog, "powershell zzz-missing") == []


def test_multiple_keyword_args(catalog):
    assert search_templates(catalog, "nc freebsd") == search_templates(catalog, "nc freebsd")


def test_filters_and_limit(catalog):
    res = search_templates(catalog, "nc", category="ReverseShell", limit=3)
    assert 0 < len(res) <= 3
    res = search_templates(catalog, "nc", os_="windows")
    assert res and all("windows" in [o.lower() for o in t["os"]] for t in res)


def test_cli_search_json_schema(tmp_path, capsys):
    code = main(["search", "bash", "--limit", "3", "--format", "json"])
    assert code == 0
    body = json.loads(capsys.readouterr().out)
    assert body["ok"] is True
    assert body["command"] == "search"
    assert body["meta"]["keyword"] == "bash"
    assert body["meta"]["returned_count"] == 3
    assert all({"id", "name", "description", "os", "category", "required_parameters"} <= set(t)
               for t in body["data"])


def test_cli_search_no_matches_exit0(capsys):
    code = main(["search", "zzz-not-a-template", "--format", "json"])
    assert code == 0
    body = json.loads(capsys.readouterr().out)
    assert body["ok"] is True and body["data"] == []
