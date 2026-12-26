"""Start the app and open it in the browser: python -m app"""

from __future__ import annotations

import argparse
import json
import logging
import socket
import sys
import threading
import urllib.request
import webbrowser

import uvicorn

from app.config import Settings
from app.engines.registry import create_engines
from app.ui.server import create_app

logger = logging.getLogger("app")


def _is_already_running(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/status", timeout=2) as response:  # noqa: S310
            return bool(json.load(response).get("app") == "malayalam-tts")
    except (OSError, ValueError):
        return False


def _is_port_in_use(host: str, port: int) -> bool:
    with socket.socket() as probe:
        return probe.connect_ex((host, port)) == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Malayalam text to speech")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    settings = Settings()
    url = f"http://{settings.host}:{settings.port}"
    if _is_already_running(url):
        logger.info("The app is already running at %s", url)
        if not arguments.no_browser:
            webbrowser.open(url)
        return 0
    if _is_port_in_use(settings.host, settings.port):
        logger.error("Port %d is used by another app. Set MTTS_PORT to another.", settings.port)
        return 1

    if not arguments.no_browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    logger.info("Malayalam TTS is running at %s. Press Control-C to stop.", url)
    uvicorn.run(
        create_app(create_engines(settings.models_dir), settings),
        host=settings.host,
        port=settings.port,
        log_level="warning",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
