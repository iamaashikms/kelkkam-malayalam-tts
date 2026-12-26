import { attachSpectrum } from "./spectrum.js";

const $ = (id) => document.getElementById(id);
const POLL_MS = 600;
const ACTIVE = ["queued", "preparing", "converting"];

let maxChars = Infinity;
let formats = ["wav"];
let engines = [];
let jobId = null;
let recordings = []; // newest first
let current = null; // the recording in the player
let resume = { place: 0, playing: false };

const SOUND = {
  speed: { normal: 1, show: (v) => `${v.toFixed(2)}×` },
  pitch: { normal: 0, show: (v) => (v ? `${v > 0 ? "+" : "−"}${Math.abs(v)}` : "normal") },
  tone: { normal: 0, show: (v) => (v ? `${v > 0 ? "+" : "−"}${Math.abs(v)}` : "normal") },
};
const SOUND_NAMES = Object.keys(SOUND);

async function api(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("The app is not responding. Start it again, then reload this page.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof body.detail === "string" ? body.detail : "The request failed.";
    throw Object.assign(new Error(detail), { status: response.status });
  }
  return body;
}

function showError(message) {
  $("error").textContent = message ?? "";
  $("error").hidden = !message;
}

function setBusy(busy) {
  $("convert").disabled = busy;
  $("cancel").hidden = !busy;
  $("cancel").disabled = false;
  $("cancel").textContent = "Stop";
}

function setStatus(message, fraction) {
  $("progress").hidden = false;
  $("status").textContent = message;
  $("bar").hidden = fraction === null;
  if (fraction === undefined) $("bar").removeAttribute("value");
  else if (fraction !== null) $("bar").value = fraction;
}

function formatTime(seconds) {
  const total = Math.max(1, Math.round(seconds));
  if (total < 60) return `${total} sec`;
  const minutes = Math.floor(total / 60);
  if (minutes < 60) return `${minutes} min ${total % 60} sec`;
  return `${Math.floor(minutes / 60)} hr ${minutes % 60} min`;
}

function showJob(job) {
  if (job.status === "queued") setStatus("Waiting for the previous conversion to finish…");
  if (job.status === "preparing") setStatus("Loading the voice…");
  if (job.status === "converting") {
    const left = job.seconds_left ? `, about ${formatTime(job.seconds_left)} left` : "";
    setStatus(`Converting: ${job.done} of ${job.total} parts done${left}`, job.done / job.total);
  }
  if (job.status === "cancelled") {
    setStatus("Stopped. Convert the same text again to continue where it stopped.", null);
  }
  if (job.status === "failed") {
    $("progress").hidden = true;
    showError(job.error);
  }
  if (job.status === "done") {
    setStatus(`Done in ${formatTime(job.recording.seconds_taken)}.`, 1);
    addFinished(job.recording);
  }
}

function addFinished(recording) {
  recordings = [recording, ...recordings.filter((other) => other.id !== recording.id)];
  if ($("player").paused) select(recording); // never interrupt what is being listened to
  showRecordings();
}

function speakerOf(recording) {
  const engine = engines.find((e) => e.id === recording.engine);
  const label = (list, id) => list?.find((item) => item.id === id)?.label.split(" – ")[0] ?? id;
  const mood = recording.mood && label(engine?.moods, recording.mood);
  const voice = label(engine?.voices, recording.voice);
  return [engine?.label ?? recording.engine, voice, mood].filter(Boolean).join(" · ");
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.textContent = text;
  return node;
}

function button(text, name, action) {
  const node = element("button", "", text);
  node.type = "button";
  node.setAttribute("aria-label", `${text}: ${name}`);
  node.addEventListener("click", action);
  return node;
}

function showRecordings() {
  $("library").hidden = recordings.length === 0;
  $("recordings").replaceChildren(
    ...recordings.map((recording) => {
      const name = recording.id;
      const about = element("div", "about", "");
      const preview = element("p", "preview", recording.text);
      preview.lang = "ml";
      const facts = [
        speakerOf(recording),
        `${formatTime(recording.duration)} long`,
        formatCount(recording.words, "word"),
        `made in ${formatTime(recording.seconds_taken)}`,
      ];
      about.append(
        element("p", "speaker", name),
        preview,
        element("p", "hint", facts.join(" · ")),
      );
      const row = element("li", "", "");
      row.setAttribute("aria-current", String(recording.id === current?.id));
      row.append(
        about,
        button("Play", name, () => {
          select(recording);
          showRecordings();
          $("player").play().catch(() => {});
          $("result").scrollIntoView({ block: "nearest" });
        }),
        button("Delete", name, () => remove(recording)),
      );
      return row;
    }),
  );
}

function select(recording) {
  current = recording;
  resume = { place: 0, playing: false };
  $("now").textContent = recording.id;
  $("result").hidden = false;
  loadAudio({ fromStart: true });
  $("result").scrollIntoView({ block: "nearest" });
}

function closePlayer() {
  current = null;
  $("player").pause();
  $("player").removeAttribute("src");
  $("player").load();
  $("result").hidden = true;
}

async function remove(recording) {
  if (!window.confirm(`Delete this audio?\n${recording.id}`)) return;
  showError(null);
  try {
    await api(`/api/recordings/${encodeURIComponent(recording.id)}`, { method: "DELETE" });
  } catch (error) {
    if (error.status !== 404) return showError(error.message); // 404: it is gone already
  }
  recordings = recordings.filter((other) => other.id !== recording.id);
  if (current?.id === recording.id) closePlayer();
  showRecordings();
}

function audioUrl(format) {
  const changed = SOUND_NAMES.filter((name) => Number($(name).value) !== SOUND[name].normal);
  const query = new URLSearchParams(changed.map((name) => [name, $(name).value])).toString();
  return `/api/recordings/${encodeURIComponent(current.id)}/audio.${format}${query && `?${query}`}`;
}

/** Put the finished audio in the player with the current sound, at the same place in the text. */
function loadAudio({ fromStart = false } = {}) {
  const player = $("player");
  if (player.readyState > 0 && !fromStart) {
    // Not while an earlier change is still loading: then the last known place counts.
    resume = { place: player.currentTime / player.duration, playing: !player.paused };
  }
  player.src = audioUrl("wav");
  player.onloadedmetadata = () => {
    if (resume.place < 1) player.currentTime = resume.place * player.duration;
    if (resume.playing) player.play().catch(() => {});
  };
  $("downloads").replaceChildren(
    ...formats.map((format) => {
      const link = document.createElement("a");
      link.className = "button";
      link.href = audioUrl(format);
      link.download = `${current.id}.${format}`;
      link.textContent = `Download ${format.toUpperCase()}`;
      return link;
    }),
  );
}

function showSoundValues() {
  for (const name of SOUND_NAMES) {
    const text = SOUND[name].show(Number($(name).value));
    $(`${name}-value`).textContent = text;
    $(name).setAttribute("aria-valuetext", text);
  }
}

function soundChanged() {
  showSoundValues();
  for (const name of SOUND_NAMES) localStorage.setItem(name, $(name).value);
  showError(null);
  if (current) loadAudio();
}

function fillSelect(id, options, saved) {
  $(id).replaceChildren(...options.map((option) => new Option(option.label, option.id)));
  if (options.some((option) => option.id === saved)) $(id).value = saved;
}

function currentEngine() {
  return engines.find((engine) => engine.id === $("engine").value);
}

function showEngine() {
  const engine = currentEngine();
  fillSelect("voice", engine.voices, localStorage.getItem(`voice-${engine.id}`));
  fillSelect("mood", engine.moods, localStorage.getItem(`mood-${engine.id}`));
  $("mood-field").hidden = engine.moods.length === 0;
  $("engine-note").textContent = engine.description;
}

async function follow(id) {
  jobId = id;
  localStorage.setItem("job", id);
  setBusy(true);
  try {
    for (;;) {
      const job = await api(`/api/jobs/${id}`);
      showJob(job);
      if (!ACTIVE.includes(job.status)) return job;
      await new Promise((resolve) => setTimeout(resolve, POLL_MS));
    }
  } finally {
    setBusy(false);
  }
}

function formatCount(number, unit) {
  return `${number.toLocaleString("en")} ${unit}${number === 1 ? "" : "s"}`;
}

function updateCount() {
  const text = $("text").value;
  const words = text.split(/\s+/).filter(Boolean).length;
  const over = text.length > maxChars ? `, over the limit of ${maxChars.toLocaleString("en")}` : "";
  $("count").textContent =
    `${formatCount(words, "word")} · ${formatCount(text.length, "character")}${over}`;
}

/** A refresh starts afresh: it deletes all audio and stops what is running. */
async function clearAfterRefresh() {
  const [visit] = performance.getEntriesByType("navigation");
  // Browsers also reload pages by themselves to save memory. That must not delete anything.
  if (visit?.type !== "reload" || document.wasDiscarded) return;
  await api("/api/recordings", { method: "DELETE" });
  localStorage.removeItem("job");
  $("text").value = "";
  $("name").value = "";
}

$("text").addEventListener("input", updateCount);
$("engine").addEventListener("change", () => {
  localStorage.setItem("engine", $("engine").value);
  showEngine();
});
for (const id of ["voice", "mood"]) {
  $(id).addEventListener("change", () =>
    localStorage.setItem(`${id}-${$("engine").value}`, $(id).value),
  );
}
for (const name of SOUND_NAMES) {
  $(name).addEventListener("input", showSoundValues);
  $(name).addEventListener("change", soundChanged); // when the slider is let go
}
$("reset").addEventListener("click", () => {
  for (const name of SOUND_NAMES) $(name).value = SOUND[name].normal;
  soundChanged();
});
$("player").addEventListener("error", async () => {
  if (!current) return;
  // The player does not say why, so ask the app.
  await api(audioUrl("wav"), { headers: { Range: "bytes=0-0" } })
    .then(() => showError("The audio could not be played. Try another sound setting."))
    .catch((error) => showError(error.message));
});

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(null);
  $("progress").hidden = true;
  setBusy(true);
  const name = $("name").value;
  try {
    const job = await api("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: $("text").value,
        engine: $("engine").value,
        voice: $("voice").value,
        mood: $("mood").value,
        name,
      }),
    });
    const { status } = await follow(job.id);
    // A name belongs to one recording. Keep one that was typed in the meantime.
    if (status === "done" && $("name").value === name) $("name").value = "";
  } catch (error) {
    $("progress").hidden = true;
    showError(error.message);
    setBusy(false);
  }
});

$("cancel").addEventListener("click", async () => {
  $("cancel").disabled = true;
  $("cancel").textContent = "Stopping…"; // the part being read has to finish first
  try {
    await api(`/api/jobs/${jobId}/cancel`, { method: "POST" });
  } catch (error) {
    showError(error.message);
  }
});

async function start() {
  attachSpectrum($("player"), $("spectrum"));
  updateCount();
  try {
    await clearAfterRefresh();
    updateCount();
    const status = await api("/api/status");
    ({ formats, engines, max_text_chars: maxChars } = status);
    const usable = engines.filter((engine) => engine.installed);
    if (usable.length === 0) {
      $("convert").disabled = true;
      showError("No voice engine is installed yet. Run ./scripts/setup.sh, then restart the app.");
      return;
    }
    $("engine").replaceChildren(
      ...engines.map((engine) => {
        const label = engine.installed ? engine.label : `${engine.label} (not installed)`;
        const option = new Option(label, engine.id);
        option.disabled = !engine.installed;
        return option;
      }),
    );
    const saved = localStorage.getItem("engine");
    $("engine").value = (usable.find((engine) => engine.id === saved) ?? usable[0]).id;
    showEngine();
    recordings = await api("/api/recordings");
    showRecordings();
    if (formats.length === 1) {
      $("sound").disabled = true;
      $("sound-note").textContent = "Install FFmpeg (brew install ffmpeg) to use these settings.";
    } else {
      for (const name of SOUND_NAMES) $(name).value = localStorage.getItem(name) ?? SOUND[name].normal;
    }
    showSoundValues();
  } catch (error) {
    showError(error.message);
    return;
  }
  // When the page is opened again, pick up a conversion that is still running.
  const last = localStorage.getItem("job");
  if (!last) return;
  const job = await api(`/api/jobs/${last}`).catch(() => null);
  if (job && ACTIVE.includes(job.status)) await follow(last).catch((error) => showError(error.message));
}

start();
