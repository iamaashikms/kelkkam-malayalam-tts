"""Install and use the app like a new user: python scripts/try_install.py FOLDER

Runs start.sh or start.bat, waits for the page, makes a sentence with every Piper voice, changes its
sound and deletes it. A copy of the speech stays in FOLDER. Needs only Python itself.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = "4749"
TEXT = "ഇന്ന് നല്ല മഴയാണ്. 1990-ൽ ആണ് ഞാൻ ജനിച്ചത്. നമുക്ക് ഒരു coffee കുടിക്കാം."


def call(path: str, body: object = None, method: str | None = None) -> bytes:
    request = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{urllib.parse.quote(path, safe='/?=&')}",
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
        return bytes(response.read())


def wait_for_app(app: subprocess.Popen[bytes]) -> dict[str, object]:
    for _ in range(900):
        if app.poll() is not None:
            sys.exit(f"The app ended with code {app.returncode}")
        try:
            return dict(json.loads(call("/api/status")))
        except (urllib.error.URLError, OSError):
            time.sleep(1)
    sys.exit("The app did not start")


def convert(voice: str, name: str) -> dict[str, object]:
    job = json.loads(
        call("/api/jobs", {"text": TEXT, "engine": "piper", "voice": voice, "name": name})
    )
    while job["status"] in ("queued", "preparing", "converting"):
        time.sleep(0.3)
        job = json.loads(call(f"/api/jobs/{job['id']}"))
    if job["status"] != "done":
        sys.exit(f"The conversion failed: {job}")
    return dict(job["recording"])


def main() -> None:
    results = Path(sys.argv[1]).resolve()
    data = results / "data"  # not the folder that holds the user's own audio
    data.mkdir(parents=True, exist_ok=True)
    start = ["cmd", "/c", "start.bat"] if sys.platform == "win32" else ["./start.sh"]
    app = subprocess.Popen(  # noqa: S603
        [*start, "--no-browser"],
        cwd=ROOT,
        env={**os.environ, "MTTS_PORT": PORT, "MTTS_DATA_DIR": str(data)},
    )
    try:
        status = wait_for_app(app)
        engines = {e["id"]: e for e in status["engines"]}  # type: ignore[attr-defined]
        print("Engines:", list(engines), "Formats:", status["formats"], flush=True)
        for voice in engines["piper"]["voices"]:
            recording = convert(voice["id"], "")
            for sound in ("wav", "mp3", "m4a", "mp3?speed=1.2&pitch=-2&tone=3"):
                audio = call(f"/api/recordings/{recording['id']}/audio.{sound}")
                if sound == "wav":
                    (results / f"{sys.platform}-{voice['id']}.wav").write_bytes(audio)
                print(voice["id"], sound, len(audio), "bytes", flush=True)
            print(f"{recording['duration']:.1f} s of speech in {recording['seconds_taken']:.1f} s")
        call("/api/recordings", method="DELETE")
        left = list((data / "generated").iterdir())
        if left:
            sys.exit(f"Not deleted: {left}")
        print("Everything works.")
    finally:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(app.pid)], check=False)  # noqa: S603, S607
        else:
            app.terminate()


if __name__ == "__main__":
    main()
