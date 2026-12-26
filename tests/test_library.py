from __future__ import annotations

from pathlib import Path

import pytest

from app.services.library import Library, Recording, count_words, preview


def add(library: Library, recording_id: str) -> Recording:
    recording = Recording(recording_id, "മഴ", 1, "maya", "Jahnavi", "", 1.0, 2.0)
    library.wav(recording_id).write_bytes(b"audio")
    library.add(recording)
    return recording


def test_ids_are_readable_safe_and_different() -> None:
    first, second = (Library.new_id("svara", "Malayalam (Female)") for _ in range(2))
    assert "_svara-Malayalam-Female_" in first
    assert first != second


def test_newest_first_and_damaged_entries_are_skipped(tmp_path: Path) -> None:
    library = Library(tmp_path)
    assert library.all() == []
    old, new = add(library, "2026-01-01_a"), add(library, "2026-01-02_b")
    (tmp_path / "broken.json").write_text("{")
    (tmp_path / "broken.wav").touch()
    add(library, "lost")
    library.wav("lost").unlink()
    assert library.all() == [new, old]


@pytest.mark.parametrize("bad", ["../secret", "a/b", "", ".", "a.b"])
def test_ids_cannot_leave_the_folder(tmp_path: Path, bad: str) -> None:
    folder = tmp_path / "generated"
    folder.mkdir()
    (tmp_path / "secret.wav").touch()
    (tmp_path / "secret.json").write_text("{}")
    assert Library(folder).get(bad) is None


def test_deleting_leaves_similar_names_alone(tmp_path: Path) -> None:
    library = Library(tmp_path)
    add(library, "a")
    add(library, "ab")
    for name in ("a.mp3", "a-s1.5p0t0.wav", "ab.mp3"):
        (tmp_path / name).touch()
    library.delete("a")
    assert {p.name for p in tmp_path.iterdir()} == {"ab.wav", "ab.json", "ab.mp3"}
    library.clear()
    assert list(tmp_path.glob("*.json")) == []
    assert list(tmp_path.glob("*.wav")) == []


def test_words_and_preview() -> None:
    assert count_words("  ഇന്ന് നല്ല\n\nമഴയാണ്. ") == 3
    assert count_words(" ") == 0
    assert preview("ഒന്ന്\n രണ്ട്") == "ഒന്ന് രണ്ട്"
    assert len(preview("അ" * 1000)) == 161
