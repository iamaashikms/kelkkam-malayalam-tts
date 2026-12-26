from __future__ import annotations

from pathlib import Path

import pytest

from app.services.library import Library, Recording, count_words, preview


def add(library: Library, recording_id: str, created: float = 0.0) -> Recording:
    recording = Recording(recording_id, "മഴ", 1, "maya", "Jahnavi", "", 1.0, 2.0, created)
    library.wav(recording_id).write_bytes(b"audio")
    library.add(recording)
    return recording


def test_a_taken_name_gets_a_number(tmp_path: Path) -> None:
    library = Library(tmp_path)
    for expected in ("scene", "scene_2", "scene_3"):
        assert library.free_id("scene") == expected
        add(library, expected)


def test_order_is_by_time_not_by_name(tmp_path: Path) -> None:
    library = Library(tmp_path)
    first, second = add(library, "z", created=1.0), add(library, "a", created=2.0)
    assert library.all() == [second, first]


def test_newest_first_and_damaged_entries_are_skipped(tmp_path: Path) -> None:
    library = Library(tmp_path)
    assert library.all() == []
    old, new = add(library, "2026-01-01_a"), add(library, "2026-01-02_b")
    (tmp_path / "broken.json").write_text("{")
    (tmp_path / "broken.wav").touch()
    add(library, "lost")
    library.wav("lost").unlink()
    assert library.all() == [new, old]


@pytest.mark.parametrize("bad", ["../secret", "a/b", "", ".", "..", "a~b", "അ" * 300])
def test_ids_cannot_leave_the_folder(tmp_path: Path, bad: str) -> None:
    folder = tmp_path / "generated"
    folder.mkdir()
    (tmp_path / "secret.wav").touch()
    (tmp_path / "secret.json").write_text("{}")
    assert Library(folder).get(bad) is None


def test_deleting_leaves_similar_names_alone(tmp_path: Path) -> None:
    library = Library(tmp_path)
    others = ("ab", "a-b", "a.b", "a [1]")
    for name in ("a", *others):
        add(library, name)
    for name in ("a.mp3", "a~s1.5p0t0.wav", "ab.mp3", "a [1]~s1.5p0t0.wav"):
        (tmp_path / name).touch()
    library.delete("a")
    assert {p.name for p in tmp_path.iterdir()} == {
        *(f"{name}.{suffix}" for name in others for suffix in ("wav", "json")),
        "ab.mp3",
        "a [1]~s1.5p0t0.wav",
    }
    library.clear()
    assert list(tmp_path.iterdir()) == []


def test_words_and_preview() -> None:
    assert count_words("  ഇന്ന് നല്ല\n\nമഴയാണ്. ") == 3
    assert count_words(" ") == 0
    assert preview("ഒന്ന്\n രണ്ട്") == "ഒന്ന് രണ്ട്"
    assert len(preview("അ" * 1000)) == 161
