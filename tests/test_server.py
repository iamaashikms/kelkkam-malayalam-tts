from __future__ import annotations

import io
import threading
import time
from collections.abc import Iterator
from typing import Any
from urllib.parse import quote

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from app.audio.export import ffmpeg_path
from app.config import Settings
from app.core.errors import ModelLoadError
from app.engines.base import Mood
from app.engines.maya import MayaEngine
from app.ui.server import create_app
from tests.conftest import RATE, FakeEngine, tone

URL = "http://127.0.0.1"


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app([FakeEngine()], settings), base_url=URL) as client:
        yield client


def start(client: TestClient, text: str = "നമസ്കാരം, സുഖമാണോ?", voice: str = "A", **choice: str) -> Any:
    body = {"text": text, "engine": "fake", "voice": voice, **choice}
    return client.post("/api/jobs", json=body)


def wait(client: TestClient, job_id: str) -> dict[str, Any]:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        job: dict[str, Any] = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in {"done", "failed", "cancelled"}:
            return job
        time.sleep(0.02)
    raise AssertionError("The job did not finish")


def test_page_and_its_files_are_served_without_outside_links(client: TestClient) -> None:
    for path in ("/", "/app.js", "/spectrum.js", "/style.css", "/icon.svg"):
        response = client.get(path)
        assert response.status_code == 200
        assert "https://" not in response.text
        assert "default-src 'self'" in response.headers["content-security-policy"]


def test_convert_play_and_download(client: TestClient) -> None:
    response = start(client)
    assert response.status_code == 202
    job = wait(client, response.json()["id"])
    assert job["status"] == "done"
    recording = job["recording"]
    assert (recording["engine"], recording["voice"], recording["words"]) == ("fake", "A", 2)
    assert recording["seconds_taken"] >= 0
    url = f"/api/recordings/{recording['id']}/audio"
    audio = client.get(f"{url}.wav")
    assert audio.headers["content-type"] == "audio/wav"
    samples, rate = sf.read(io.BytesIO(audio.content))
    assert rate == RATE
    assert len(samples) / rate == pytest.approx(recording["duration"], abs=0.01)
    # Players need byte ranges to jump to another position.
    part = client.get(f"{url}.wav", headers={"Range": "bytes=0-99"})
    assert part.status_code == 206
    if ffmpeg_path():
        assert client.get(f"{url}.mp3").status_code == 200


@pytest.mark.parametrize("text", ["", "   ", "!!!", "അ" * 20_001])
def test_invalid_text_gives_a_clear_message(client: TestClient, text: str) -> None:
    response = start(client, text)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_unknown_voice_job_and_format(client: TestClient) -> None:
    assert start(client, voice="Nobody").status_code == 422
    assert start(client, engine="nothing").status_code == 422
    assert start(client, mood="sad").status_code == 422, "this engine has no moods"
    assert client.get("/api/jobs/none").status_code == 404
    job = wait(client, start(client).json()["id"])
    assert client.get(f"/api/recordings/{job['recording']['id']}/audio.exe").status_code == 422


def test_switching_engines_and_moods(settings: Settings) -> None:
    plain = FakeEngine(engine_id="plain")
    acting = FakeEngine(engine_id="acting", moods=(Mood("neutral", "Normal"), Mood("sad", "Sad")))
    with TestClient(create_app([plain, acting], settings), base_url=URL) as client:
        engines = client.get("/api/status").json()["engines"]
        assert [e["id"] for e in engines] == ["plain", "acting"]
        assert [m["id"] for m in engines[1]["moods"]] == ["neutral", "sad"]
        job = start(client, engine="acting", mood="sad").json()
        assert wait(client, job["id"])["status"] == "done"
        assert start(client, engine="acting", mood="bored").status_code == 422
    assert not plain.spoken
    assert acting.spoken_moods == ["sad"]


@pytest.mark.skipif(ffmpeg_path() is None, reason="needs FFmpeg")
def test_sound_settings_change_the_audio(client: TestClient) -> None:
    recording = wait(client, start(client).json()["id"])["recording"]
    url = f"/api/recordings/{recording['id']}/audio.wav"
    samples, rate = sf.read(io.BytesIO(client.get(url, params={"speed": 2}).content))
    assert len(samples) / rate == pytest.approx(recording["duration"] / 2, rel=0.05)
    for wrong in ({"speed": 9}, {"pitch": -20}, {"tone": 50}, {"speed": "nan"}):
        assert client.get(url, params=wrong).status_code == 422


def test_generated_audio_is_listed_and_deleted_one_by_one(
    client: TestClient, settings: Settings
) -> None:
    first = wait(client, start(client, voice="A").json()["id"])["recording"]
    second = wait(client, start(client, voice="B").json()["id"])["recording"]
    listed = client.get("/api/recordings").json()
    assert {r["voice"] for r in listed} == {"A", "B"}
    assert listed[0]["text"] == listed[1]["text"], "the same text with two voices"
    if ffmpeg_path():
        client.get(f"/api/recordings/{first['id']}/audio.mp3?speed=1.5")

    assert client.delete(f"/api/recordings/{first['id']}").status_code == 204
    assert client.get("/api/recordings").json() == [second]
    assert client.delete(f"/api/recordings/{first['id']}").status_code == 404
    names = {path.name for path in settings.generated_dir.iterdir()}
    assert names == {f"{second['id']}.wav", f"{second['id']}.json"}


def test_names_of_generated_audio(client: TestClient, settings: Settings) -> None:
    def convert(**choice: str) -> str:
        job = wait(client, start(client, "രാത്രി, ആരോ വാതിലിൽ മുട്ടി.", **choice).json()["id"])
        return str(job["recording"]["id"])

    assert convert(name=" എന്റെ കഥ 1/2 ") == "എന്റെ കഥ 1_2"
    assert convert() == "രാത്രി_ആരോ_Voice_A"
    assert convert(voice="B", name="  ") == "രാത്രി_ആരോ_Voice_B"
    assert convert(voice="B") == "രാത്രി_ആരോ_Voice_B_2"
    names = [recording["id"] for recording in client.get("/api/recordings").json()]
    assert len(names) == 4
    for name in names:
        assert (settings.generated_dir / f"{name}.wav").is_file()
        audio = client.get(f"/api/recordings/{quote(name)}/audio.wav")
        assert audio.status_code == 200
        assert quote(f"{name}.wav") in audio.headers["content-disposition"]
        assert client.delete(f"/api/recordings/{quote(name)}").status_code == 204
    assert list(settings.generated_dir.iterdir()) == []


def test_generated_audio_is_still_there_after_a_restart(settings: Settings) -> None:
    with TestClient(create_app([FakeEngine()], settings), base_url=URL) as client:
        recording = wait(client, start(client).json()["id"])["recording"]
    with TestClient(create_app([FakeEngine()], settings), base_url=URL) as client:
        assert client.get("/api/recordings").json() == [recording]
        assert client.get(f"/api/recordings/{recording['id']}/audio.wav").status_code == 200


def test_clearing_stops_work_and_deletes_everything(settings: Settings) -> None:
    speaking, release = threading.Event(), threading.Event()

    def speak(text: str, seed: int) -> np.ndarray:
        if "നീണ്ട" in text:
            speaking.set()
            release.wait(5)
        return tone(len(text) / 14)

    engine = FakeEngine(speak)
    with TestClient(create_app([engine], settings), base_url=URL) as client:
        wait(client, start(client).json()["id"])
        running = start(client, "\n".join(["ഇത് ഒരു നീണ്ട വാചകം ആണ്."] * 5)).json()
        assert speaking.wait(5)
        assert client.delete("/api/recordings").status_code == 204
        assert client.get("/api/recordings").json() == []
        assert client.get(f"/api/jobs/{running['id']}").status_code == 404
        release.set()
    # Closing the app waits for the worker.
    assert not engine.loaded
    assert not settings.work_dir.exists()
    assert list(settings.generated_dir.iterdir()) == []


def test_new_work_after_clearing_is_kept(client: TestClient) -> None:
    wait(client, start(client).json()["id"])
    client.delete("/api/recordings")
    recording = wait(client, start(client, voice="B").json()["id"])["recording"]
    assert client.get("/api/recordings").json() == [recording]


def test_other_host_names_are_refused(client: TestClient) -> None:
    assert client.get("/api/status", headers={"Host": "evil.example"}).status_code == 400


def test_cancel_running_and_waiting_jobs(settings: Settings) -> None:
    speaking, release = threading.Event(), threading.Event()

    def speak(text: str, seed: int) -> np.ndarray:
        speaking.set()
        release.wait(5)
        return tone(len(text) / 14)

    text = "\n".join(["ഇത് ഒരു നീണ്ട വാചകം ആണ്, കേൾക്കൂ."] * 5)
    with TestClient(create_app([FakeEngine(speak)], settings), base_url=URL) as client:
        running, waiting = start(client, text).json(), start(client).json()
        assert speaking.wait(5)
        for job in (running, waiting):
            client.post(f"/api/jobs/{job['id']}/cancel")
        release.set()
        assert wait(client, running["id"])["status"] == "cancelled"
        assert wait(client, waiting["id"])["status"] == "cancelled"


def test_model_and_unexpected_failures_reach_the_page(settings: Settings) -> None:
    engine = FakeEngine()
    with TestClient(create_app([engine], settings), base_url=URL) as client:
        for error, expected in (
            (ModelLoadError("model missing"), "model missing"),
            (RuntimeError("secret detail"), "unexpected"),
            (OSError(28, "No space left on device"), "No space left"),
        ):

            def fail(error: Exception = error) -> None:
                raise error

            engine.load = fail  # type: ignore[method-assign]
            job = wait(client, start(client).json()["id"])
            assert job["status"] == "failed"
            assert expected in job["error"]
            assert "secret" not in job["error"]


def test_missing_model_is_explained(settings: Settings) -> None:
    engine = MayaEngine(settings.models_dir)
    with TestClient(create_app([engine], settings), base_url=URL) as client:
        assert client.get("/api/status").json()["engines"][0]["installed"] is False
        job = wait(client, start(client, voice="Vaidehi", engine="maya").json()["id"])
        assert "setup.sh" in job["error"]
