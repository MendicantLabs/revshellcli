"""Catalog loading, structure, provenance and listing tests."""
import pytest

from revshellcli.catalog import categories, get_template, list_templates, load_catalog
from revshellcli.errors import TemplateNotFoundError


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


def test_catalog_loads(catalog):
    assert len(catalog.templates) == 135
    assert len(catalog.listeners) == 17
    assert catalog.provenance["source_url"].endswith("reverse-shell-generator")
    assert catalog.provenance["source_commit"] == "9fda27f91b1b1f370539dd534bc3bbb1f6b49bf6"


def test_template_schema(catalog):
    for t in catalog.templates:
        assert t["id"] and t["name"] and t["command"]
        assert isinstance(t["os"], list) and isinstance(t["placeholders"], list)
        assert t["category"]


def test_list_all_and_filters(catalog):
    assert len(list_templates(catalog)) == 135
    linux = list_templates(catalog, os_="linux")
    assert all("linux" in [o.lower() for o in t["os"]] for t in linux)
    assert 0 < len(linux) < 135
    limited = list_templates(catalog, limit=10)
    assert len(limited) == 10
    cats = list_templates(catalog, category="bind")
    assert cats and all(t["category"] == "bind" for t in cats)


def test_categories(catalog):
    rows = categories(catalog)
    assert sum(r["template_count"] for r in rows) == 135
    assert {r["category"] for r in rows} == {"ReverseShell", "bind", "msfvenom", "HoaxShell", "Assembled"}


def test_get_template_found_and_missing(catalog):
    t = get_template(catalog, "bash-i")
    assert t["name"] == "Bash -i"
    with pytest.raises(TemplateNotFoundError):
        get_template(catalog, "no-such-template")
