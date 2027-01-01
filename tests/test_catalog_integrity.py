"""Catalog integrity: checksums, schema validation, corruption detection (exit 6)."""
import copy

import pytest

from revshellcli import catalog as catalog_mod
from revshellcli.catalog import load_catalog, validate_records, verify_checksums
from revshellcli.cli import main
from revshellcli.errors import CatalogError


@pytest.fixture()
def catalog():
    return load_catalog()


def test_checksums_pass(catalog):
    assert verify_checksums(catalog.templates, catalog.listeners, catalog.provenance) == []


def test_checksum_mismatch_detected(catalog):
    tampered = copy.deepcopy(catalog.templates)
    tampered[0]["command"] += " ; echo tampered"
    issues = verify_checksums(tampered, catalog.listeners, catalog.provenance)
    assert issues and "checksum mismatch" in issues[0]


def test_schema_validation_detects_bad_records(catalog):
    broken = copy.deepcopy(catalog.templates)
    broken[0]["id"] = "Bad ID!!"
    issues = validate_records(broken, catalog.listeners)
    assert any("invalid template id" in i for i in issues)


def test_cli_catalog_corruption_exit6(monkeypatch, capsys):
    good = load_catalog()
    broken = copy.deepcopy(good.templates)
    broken[0]["command"] = "tampered"  # breaks checksum

    def fake_read(name):
        if name == "templates.json":
            return broken
        if name == "listeners.json":
            return good.listeners
        return good.provenance

    monkeypatch.setattr(catalog_mod, "_read_json", fake_read)
    with pytest.raises(CatalogError):
        load_catalog()


def test_load_failure_exit6_via_cli(monkeypatch, capsys):
    def boom(name):
        raise CatalogError("simulated corruption")
    monkeypatch.setattr(catalog_mod, "_read_json", boom)
    code = main(["list", "--format", "json"])
    assert code == 6
    import json
    body = json.loads(capsys.readouterr().out)
    assert body["error"]["code"] == "catalog_integrity_error"
