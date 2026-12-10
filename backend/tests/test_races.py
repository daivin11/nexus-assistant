import os
from pathlib import Path

import pytest

from app.config import LocalConfig
from app.services.automation_engine import Automation
from app.services.file_analyzer import FileAnalyzer
from app.utils.paths import pinned_path


def test_pinned_file_cannot_be_replaced(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("content")
    with pinned_path({"root": str(tmp_path)}, "root", "a.txt"):
        with pytest.raises(OSError):
            path.rename(tmp_path / "renamed.txt")
    path.rename(tmp_path / "renamed.txt")


def test_changed_executable_folder_blocked_before_launch(tmp_path):
    import _winapi

    approved, outside = tmp_path / "approved", tmp_path / "outside"
    approved.mkdir()
    outside.mkdir()
    (approved / "program.exe").write_bytes(b"test fixture, never executed")
    (outside / "program.exe").write_bytes(b"outside fixture, never executed")
    config = LocalConfig(
        applications={"program": str(approved / "program.exe")},
        websites={"trigger": "https://example.com"},
        routines={"test": ["site:trigger", "app:program"]},
    )
    called = []

    def opener(kind, value):
        called.append(kind)
        if kind == "site":
            approved.rename(tmp_path / "original")
            _winapi.CreateJunction(str(outside), str(approved))

    result = Automation(config, opener=opener).run("test")
    assert called == ["site"]
    assert not result["ok"]


def test_file_changed_before_hash_not_reported_as_duplicate(tmp_path, monkeypatch):
    from app.services import file_analyzer

    original = file_analyzer.safe_reader
    (tmp_path / "a").write_bytes(b"abc")
    (tmp_path / "b").write_bytes(b"abc")

    def changed(roots, key, relative):
        (tmp_path / relative).write_bytes(b"changed content")
        return original(roots, key, relative)

    monkeypatch.setattr(file_analyzer, "safe_reader", changed)
    result = FileAnalyzer({"root": str(tmp_path)}).analyze("root")
    assert not result["duplicates"]
    assert result["skipped"] == 2


def test_hard_links_are_not_hashed(tmp_path):
    outside = tmp_path / "outside"
    outside.write_bytes(b"secret")
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    os.link(outside, allowed / "link")
    (allowed / "candidate").write_bytes(b"secret")
    result = FileAnalyzer({"root": str(allowed)}).analyze("root")
    assert result["skipped"] == 1
    assert not result["duplicates"]


def test_registered_executable_is_pinned_during_open(tmp_path):
    executable = tmp_path / "registered.exe"
    executable.write_bytes(b"test fixture, never executed")
    called = []

    def opener(kind, value):
        assert kind == "app"
        with pytest.raises(OSError):
            Path(value).rename(tmp_path / "changed.exe")
        called.append(value)

    result = Automation(
        LocalConfig(applications={"program": str(executable)}, routines={"test": ["app:program"]}),
        opener=opener,
    ).run("test")
    assert result["ok"] and called
