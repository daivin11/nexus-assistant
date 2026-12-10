import pytest

from app.services.file_analyzer import FileAnalyzer


def test_duplicates_and_extensions(tmp_path):
    root = tmp_path / "allowed"
    root.mkdir()
    (root / "a.txt").write_bytes(b"identical")
    (root / "b.txt").write_bytes(b"identical")
    (root / "c.txt").write_bytes(b"different")
    result = FileAnalyzer({"test": str(root)}).analyze("test")
    assert result["file_count"] == 3
    assert result["total_bytes"] == 27
    assert len(result["duplicates"]) == 1
    assert set(result["duplicates"][0]["files"]) == {"a.txt", "b.txt"}
    assert result["extensions"][".txt"] == 3


def test_path_escape_and_unknown_root(tmp_path):
    analyzer = FileAnalyzer({"test": str(tmp_path)})
    for name in ["../outside", "C:\\Windows", "a/../../outside"]:
        with pytest.raises(ValueError):
            analyzer.location("test", name)
    with pytest.raises(ValueError):
        analyzer.analyze("other")


def test_file_limit_reports_partial(tmp_path):
    for n in range(3):
        (tmp_path / str(n)).write_bytes(b"x")
    result = FileAnalyzer({"test": str(tmp_path)}, max_files=2).analyze("test")
    assert result["partial"]
    assert result["file_count"] == 2
