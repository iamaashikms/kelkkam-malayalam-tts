# 2. A local web page instead of a native window or Gradio

Date: 2026-12-26. Status: accepted.

**Context.** The interface is one text box, one button, progress and a player.

**Decision.** FastAPI with one static page in plain HTML, CSS and JavaScript.

**Consequences.** The browser supplies good Malayalam text rendering, an audio player and downloads.
No build step and nothing loaded from the internet. Gradio would add a large dependency tree and less
control over errors, resuming and accessibility.
