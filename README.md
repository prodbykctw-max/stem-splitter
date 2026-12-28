# Stem Splitter by KCTW

Installable web app (PWA) that splits a song into vocals and instrumental. Overlap defaults to 8.

- `index.html`, `app.js`, `style.css`, `sw.js`, `manifest.webmanifest`: the app, served by GitHub Pages.
- `space/`: the server that does the splitting. Put its address in `config.js`.

## The server

The splitting model (Mel-Band RoFormer) is too heavy for a plain CPU: a 30 second clip takes about 10
minutes on two cores. `space/` is set up for a Hugging Face Space on ZeroGPU hardware. Once the Space is
running, put its `https://....hf.space` address in `config.js`.
