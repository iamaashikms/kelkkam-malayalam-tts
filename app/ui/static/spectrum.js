// Moving bars that show the pitch range of the voice while a player is playing.

const BARS = 64;
const LOWEST_HZ = 80;
const HIGHEST_HZ = 9000;
const GAP = 0.3; // part of each bar that stays empty

/** Draw the sound of an audio element on a canvas, in the canvas's text colour. */
export function attachSpectrum(player, canvas) {
  const pen = canvas.getContext("2d");
  let analyser = null;
  let context = null;
  let levels = new Uint8Array(0);
  let running = false;

  function connect() {
    // Browsers allow sound processing only after a click, so this waits for the first play.
    context = new AudioContext();
    analyser = context.createAnalyser();
    analyser.fftSize = 2048;
    analyser.smoothingTimeConstant = 0.78;
    levels = new Uint8Array(analyser.frequencyBinCount);
    context.createMediaElementSource(player).connect(analyser);
    analyser.connect(context.destination);
  }

  /** The loudest level between two frequencies, from 0 to 1. Bars get wider towards the top. */
  function barLevel(index) {
    const edge = (i) => LOWEST_HZ * (HIGHEST_HZ / LOWEST_HZ) ** (i / BARS);
    const bin = (hz) => Math.round((hz * analyser.fftSize) / context.sampleRate);
    const first = bin(edge(index));
    const last = Math.max(first + 1, bin(edge(index + 1)));
    let loudest = 0;
    for (let i = first; i < last; i++) loudest = Math.max(loudest, levels[i] ?? 0);
    return loudest / 255;
  }

  function draw() {
    const scale = window.devicePixelRatio || 1;
    const width = Math.round(canvas.clientWidth * scale);
    const height = Math.round(canvas.clientHeight * scale);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    pen.clearRect(0, 0, width, height);
    pen.fillStyle = getComputedStyle(canvas).color;
    const slot = width / BARS;
    let moving = false;
    for (let i = 0; i < BARS; i++) {
      const level = analyser ? barLevel(i) : 0;
      moving ||= level > 0;
      const bar = Math.max(2 * scale, level * height);
      pen.fillRect((i + GAP / 2) * slot, (height - bar) / 2, slot * (1 - GAP), bar);
    }
    return moving;
  }

  function frame() {
    analyser.getByteFrequencyData(levels);
    const moving = draw();
    // After a pause, go on until the bars have settled.
    running = moving || !player.paused;
    if (running) requestAnimationFrame(frame);
  }

  player.addEventListener("play", () => {
    if (!context) connect();
    context.resume();
    if (!running) {
      running = true;
      requestAnimationFrame(frame);
    }
  });
  new ResizeObserver(() => running || draw()).observe(canvas);
}
