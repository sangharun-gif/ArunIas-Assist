"""Focused tests for sources.json validation."""

import json

import pytest

import ai_agent_kolaborasi.core.sources as smod


def _write(tmp_path, data):
    p = tmp_path / "sources.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_valid_sources_pass(monkeypatch, tmp_path):
    p = _write(tmp_path, {"sources": [{"name": "a", "base_url": "https://a.test/v1"}]})
    monkeypatch.setenv("SOURCES_FILE", str(p))
    assert smod.load_sources() == [{"name": "a", "base_url": "https://a.test/v1"}]


def test_missing_file_raises(monkeypatch, tmp_path):
    missing = tmp_path / "nope.json"
    monkeypatch.setenv("SOURCES_FILE", str(missing))
    with pytest.raises(smod.SourcesFileNotFoundError):
        smod.load_sources()


def test_invalid_json_raises(monkeypatch, tmp_path):
    p = tmp_path / "sources.json"
    p.write_text("{not json", encoding="utf-8")
    monkeypatch.setenv("SOURCES_FILE", str(p))
    with pytest.raises(smod.SourcesValidationError):
        smod.load_sources()


def test_missing_sources_key_raises(monkeypatch, tmp_path):
    p = _write(tmp_path, {})
    monkeypatch.setenv("SOURCES_FILE", str(p))
    with pytest.raises(smod.SourcesValidationError):
        smod.load_sources()


def test_missing_required_field_raises(monkeypatch, tmp_path):
    p = _write(tmp_path, {"sources": [{"name": "a"}]})
    monkeypatch.setenv("SOURCES_FILE", str(p))
    with pytest.raises(smod.SourcesValidationError):
        smod.load_sources()


def test_validate_sources_rejects_bad_entry():
    with pytest.raises(smod.SourcesValidationError):
        smod.validate_sources([{"name": "a"}])
    with pytest.raises(smod.SourcesValidationError):
        smod.validate_sources("not a list")


def test_validate_sources_file_missing_path(tmp_path):
    with pytest.raises(smod.SourcesFileNotFoundError):
        smod.validate_sources_file(tmp_path / "missing.json")


def test_validate_alias_works():
    assert smod.validate([{"name": "a", "base_url": "https://a.test/v1"}]) == [
        {"name": "a", "base_url": "https://a.test/v1"}
    ]
