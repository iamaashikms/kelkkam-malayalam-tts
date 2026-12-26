const $ = (id) => document.getElementById(id);
const POLL_MS = 600;
const ACTIVE = ["queued", "preparing", "converting"];

let maxChars = Infinity;
let formats = ["wav"];
let engines = [];
let jobId = null;
let finished = null; // the conversion in the player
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
    finished = job;
    resume = { place: 0, playing: false };
    setStatus("Done.", 1);
    $("result").hidden = false;
    loadAudio();
    $("result").scrollIntoView({ block: "nearest" });
  }
}

function audioUrl(format) {
  const changed = SOUND_NAMES.filter((name) => Number($(name).value) !== SOUND[name].normal);
  const query = new URLSearchParams(changed.map((name) => [name, $(name).value])).toString();
  return `/api/jobs/${finished.id}/audio.${format}${query && `?${query}`}`;
}

/** Put the finished audio in the player with the current sound, at the same place in the text. */
function loadAudio() {
  const player = $("player");
  if (player.readyState > 0) {
    // Not while an earlier change is still loading: then the last known place counts.
    resume = { place: player.currentTime / player.duration, playing: !player.paused };
  }
  player.src = audioUrl("wav");
  player.onloadedmetadata = () => {
    setStatus(`Done. The audio is ${formatTime(player.duration)} long.`, 1);
    if (resume.place < 1) player.currentTime = resume.place * player.duration;
    if (resume.playing) player.play().catch(() => {});
  };
  setStatus("Preparing the sound…", 1);
  $("downloads").replaceChildren(
    ...formats.map((format) => {
      const link = document.createElement("a");
      link.className = "button";
      link.href = audioUrl(format);
      link.download = `malayalam-speech.${format}`;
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
  if (finished) loadAudio();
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
      if (!ACTIVE.includes(job.status)) break;
      await new Promise((resolve) => setTimeout(resolve, POLL_MS));
    }
  } finally {
    setBusy(false);
  }
}

function updateCount() {
  const length = $("text").value.length;
  const over = length > maxChars ? `, over the limit of ${maxChars.toLocaleString("en")}` : "";
  $("count").textContent = `${length.toLocaleString("en")} characters${over}`;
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
  if (!finished) return;
  $("progress").hidden = true;
  // The player does not say why, so ask the app.
  await api(audioUrl("wav"), { headers: { Range: "bytes=0-0" } })
    .then(() => showError("The audio could not be played. Try another sound setting."))
    .catch((error) => showError(error.message));
});

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(null);
  finished = null;
  $("result").hidden = true;
  $("player").removeAttribute("src");
  $("progress").hidden = true;
  setBusy(true);
  try {
    const job = await api("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: $("text").value,
        engine: $("engine").value,
        voice: $("voice").value,
        mood: $("mood").value,
      }),
    });
    await follow(job.id);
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
  updateCount();
  try {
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
  // After a page reload, pick up the last conversion if the app still has it.
  const last = localStorage.getItem("job");
  if (last) await follow(last).catch(() => localStorage.removeItem("job"));
}

start();
