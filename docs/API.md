# Malayalam TTS API

While the app runs, any program on the same computer can turn Malayalam text into speech over HTTP: scripts,
video tools, n8n, Shortcuts or your own app. No key, no account, no limits, no cost.

| | |
|---|---|
| Base address | `http://127.0.0.1:4740` (change the port with `MTTS_PORT`) |
| Requests | JSON, with the header `Content-Type: application/json` |
| Machine-readable description | `http://127.0.0.1:4740/openapi.json` (OpenAPI 3) |
| Start without a browser window | `./start.sh --no-browser`, on Windows `start.bat --no-browser` |

**Contents:** [Quick start](#quick-start) · [Python](#python) · [JavaScript](#javascript) ·
[Endpoints](#endpoints) · [Errors](#errors) · [Good to know](#good-to-know)

## Quick start

Making speech takes three steps: start a job, wait until it is done, download the audio.

```bash
# 1. Start a job. The answer contains its id.
curl -s http://127.0.0.1:4740/api/jobs \
  -H 'Content-Type: application/json' \
  -d '{"text": "നമസ്കാരം! സുഖമാണോ?", "engine": "piper", "voice": "meera", "name": "hello"}'

# 2. Ask for its progress until "status" is "done". Put the id from step 1 in place of JOB_ID.
curl -s http://127.0.0.1:4740/api/jobs/JOB_ID

# 3. Download. "hello" is recording.id from step 2.
curl -s -o hello.mp3 http://127.0.0.1:4740/api/recordings/hello/audio.mp3
```

## Python

Needs nothing but Python itself.

```python
import json
import time
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:4740/api"


def call(path, body=None):
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(BASE + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def speak(text, file, engine="maya", voice="Jahnavi", mood=""):
    job = call("/jobs", {"text": text, "engine": engine, "voice": voice, "mood": mood})
    while job["status"] in ("queued", "preparing", "converting"):
        time.sleep(0.5)
        job = call(f"/jobs/{job['id']}")
    if job["status"] != "done":
        raise RuntimeError(job["error"] or job["status"])
    name = urllib.parse.quote(job["recording"]["id"])  # names can contain Malayalam letters
    urllib.request.urlretrieve(f"{BASE}/recordings/{name}/audio.mp3", file)


speak("രാത്രി ആരോ വാതിലിൽ മുട്ടി.", "story.mp3")
```

## JavaScript

For Node.js 18 or newer. Save it as `speak.mjs`.

```javascript
import { writeFile } from "node:fs/promises";

const BASE = "http://127.0.0.1:4740/api";

async function call(path, options) {
  const response = await fetch(BASE + path, options);
  if (!response.ok) throw new Error(await response.text());
  return response;
}

async function speak(text, file, engine = "maya", voice = "Jahnavi", mood = "") {
  let job = await (await call("/jobs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, engine, voice, mood }),
  })).json();
  while (["queued", "preparing", "converting"].includes(job.status)) {
    await new Promise((resolve) => setTimeout(resolve, 500));
    job = await (await call(`/jobs/${job.id}`)).json();
  }
  if (job.status !== "done") throw new Error(job.error ?? job.status);
  const name = encodeURIComponent(job.recording.id);
  const audio = await call(`/recordings/${name}/audio.mp3`);
  await writeFile(file, Buffer.from(await audio.arrayBuffer()));
}

await speak("രാത്രി ആരോ വാതിലിൽ മുട്ടി.", "story.mp3");
```

## Endpoints

| Method | Address | What it does |
|---|---|---|
| `GET` | [`/api/status`](#get-apistatus) | Lists engines, voices, moods and audio formats |
| `POST` | [`/api/jobs`](#post-apijobs) | Starts turning text into speech |
| `GET` | [`/api/jobs/{id}`](#get-apijobsid) | Shows the progress and the result |
| `POST` | [`/api/jobs/{id}/cancel`](#post-apijobsidcancel) | Stops a job |
| `GET` | [`/api/recordings`](#get-apirecordings) | Lists the finished audio |
| `GET` | [`/api/recordings/{id}/audio.{format}`](#get-apirecordingsidaudioformat) | Downloads audio, with speed, pitch and tone |
| `DELETE` | [`/api/recordings/{id}`](#delete-apirecordingsid) | Deletes one recording |
| `DELETE` | [`/api/recordings`](#delete-apirecordings) | Deletes everything and stops all jobs |

### `GET /api/status`

Ask this first: it gives the exact ids to use, and tells which engines are installed.

```json
{
  "app": "malayalam-tts",
  "engines": [
    {
      "id": "piper",
      "label": "Piper",
      "description": "Very fast and light. Good for drafts and older computers; sounds plainer.",
      "installed": true,
      "voices": [{"id": "meera", "label": "Meera – woman, clear reader"}],
      "moods": []
    }
  ],
  "formats": ["wav", "mp3", "m4a"],
  "max_text_chars": 500000
}
```

| Engine | Voices | Moods |
|---|---|---|
| `maya` | `Jahnavi` `Charvi` `Malini` `Vaidehi` `Ahana` (women), `Anirban` `Vasant` `Siddhant` `Nakul` `Satvik` (men) | none |
| `svara` | `Malayalam (Female)` `Malayalam (Male)` | `neutral` `happy` `sad` `fear` `anger` `surprise` `disgust` |
| `piper` | `meera` `jahnavi` `charvi` (women), `arjun` (man) | none |

Ids are case-sensitive: `Charvi` belongs to Maya, `charvi` to Piper. `formats` is only `["wav"]` when
FFmpeg is not installed.

### `POST /api/jobs`

| Field | Needed | Meaning |
|---|---|---|
| `text` | yes | The text, up to 500,000 characters. It is split and joined for you |
| `engine` | yes | `maya`, `svara` or `piper` |
| `voice` | yes | A voice id of that engine |
| `mood` | for `svara` | A mood id. Leave it out for the other engines |
| `name` | no | Name of the audio file. Without it: the first two words and the voice |

Answers at once with `202` and the job:

```json
{
  "id": "aa5f026d1f524886866b6b72bc8ef250",
  "status": "queued",
  "done": 0,
  "total": 0,
  "seconds_left": null,
  "recording": null,
  "error": null
}
```

### `GET /api/jobs/{id}`

The same object with its present state.

| Field | Meaning |
|---|---|
| `status` | `queued`, `preparing` (loading the voice), `converting`, then `done`, `failed` or `cancelled` |
| `done`, `total` | Finished parts of the text, and all parts |
| `seconds_left` | Estimated time, or `null` while unknown |
| `recording` | The result when `status` is `done`, otherwise `null` |
| `error` | What went wrong when `status` is `failed`, otherwise `null` |

A finished job contains its recording:

```json
{
  "id": "hello",
  "text": "നമസ്കാരം! സുഖമാണോ?",
  "words": 2,
  "engine": "piper",
  "voice": "meera",
  "mood": "",
  "duration": 2.74,
  "seconds_taken": 0.98,
  "created": 1798372811.7
}
```

`duration` and `seconds_taken` are in seconds, `created` is a Unix time, and `text` is a preview of up to 160
characters. `id` can differ from the name you asked for: signs that do not fit in a file name are removed,
and a name that is taken gets `_2`, `_3` and so on.

### `POST /api/jobs/{id}/cancel`

Stops the job after the part being read. Finished parts are kept for 7 days, so the same text with the same
voice continues from there. Needs no body.

### `GET /api/recordings`

A list of recordings like the one above.

### `GET /api/recordings/{id}/audio.{format}`

`format` is `wav`, `mp3` or `m4a`. These settings can be added, for example
`/api/recordings/hello/audio.mp3?speed=1.2&pitch=-2&tone=1`:

| Setting | From | To | Normal | Meaning |
|---|---|---|---|---|
| `speed` | 0.5 | 2 | 1 | Slower or faster, with the same pitch |
| `pitch` | -6 | 6 | 0 | Deeper or higher, in semitones |
| `tone` | -5 | 5 | 0 | Warmer or brighter |

The speech is not made again, so trying another setting takes moments. MP3, M4A and the settings need
FFmpeg. If the name contains Malayalam letters, encode it for the address as the examples do.

### `DELETE /api/recordings/{id}`

Deletes one recording. Answers `204` without a body.

### `DELETE /api/recordings`

Deletes **all** recordings, stops all jobs and frees the memory of the voices. Answers `204`.

## Errors

The answer contains a `detail` that explains the problem.

| Code | When | `detail` |
|---|---|---|
| `400` | The address uses a host name other than `127.0.0.1` or `localhost` | plain text, no JSON |
| `404` | The job or recording does not exist (any more) | a sentence |
| `422` | Empty or too long text, or an unknown engine, voice or mood | a sentence |
| `422` | A missing field, a setting out of range, or no `Content-Type: application/json` | a list with the place and the reason |
| `500` | FFmpeg could not make the audio | a sentence |

```json
{"detail": "Please choose a voice from the list."}
```

A job that starts well and fails later answers `200` with `"status": "failed"` and an `error`.

## Good to know

- **Refreshing the app's web page deletes all recordings**, also those made through the API. Download
  yours right away, or do not open the page while your script works.
- Jobs run one after another. You can send several at once: they wait as `queued`.
- The first job of an engine takes a few seconds longer, while the voice loads. Changing engines loads
  again, so group your jobs by engine.
- The server accepts connections from this computer only and has no login. Do not make it reachable from a
  network. Web pages from other addresses cannot call it, by design.
- Jobs are forgotten when the app stops. Finished recordings stay.
