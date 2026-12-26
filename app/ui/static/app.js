const $ = (id) => document.getElementById(id);
const POLL_MS = 600;
const ACTIVE = ["queued", "preparing", "converting"];

let maxChars = Infinity;
let formats = ["wav"];
let jobId = null;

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
    setStatus(`Done. The audio is ${formatTime(job.duration)} long.`, 1);
    showResult(job);
  }
}

function showResult(job) {
  const url = (format) => `/api/jobs/${job.id}/audio.${format}`;
  $("player").src = url("wav");
  $("downloads").replaceChildren(
    ...formats.map((format) => {
      const link = document.createElement("a");
      link.className = "button";
      link.href = url(format);
      link.download = `malayalam-speech.${format}`;
      link.textContent = `Download ${format.toUpperCase()}`;
      return link;
    }),
  );
  $("result").hidden = false;
  $("result").scrollIntoView({ block: "nearest" });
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
$("voice").addEventListener("change", () => localStorage.setItem("voice", $("voice").value));

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showError(null);
  $("result").hidden = true;
  $("player").removeAttribute("src");
  $("progress").hidden = true;
  setBusy(true);
  try {
    const job = await api("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("text").value, voice: $("voice").value }),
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
    ({ formats, max_text_chars: maxChars } = status);
    $("voice").replaceChildren(...status.voices.map((v) => new Option(v.label, v.id)));
    const saved = localStorage.getItem("voice");
    if (status.voices.some((v) => v.id === saved)) $("voice").value = saved;
    if (!status.model_installed) {
      $("convert").disabled = true;
      showError("The voice model is not installed yet. Run ./scripts/setup.sh, then restart the app.");
      return;
    }
  } catch (error) {
    showError(error.message);
    return;
  }
  // After a page reload, pick up the last conversion if the app still has it.
  const last = localStorage.getItem("job");
  if (last) await follow(last).catch(() => localStorage.removeItem("job"));
}

start();
