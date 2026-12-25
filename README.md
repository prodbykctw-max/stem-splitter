# Stem Splitter

Installable web app (PWA) that splits a song into vocals and instrumental using the Gabox Mel-Band Roformer FV4 model. Overlap defaults to 8.

- `index.html`, `app.js`, `style.css`, `sw.js`, `manifest.webmanifest`: the PWA, served by GitHub Pages.
- `space/`: the backend (Gradio API) that runs the 913 MB model. Deploy it as a Hugging Face Space. Put its address in `config.js`.

The model is too large to run in a phone browser, so the page uploads the song to the Space and plays or downloads the stems it returns.
