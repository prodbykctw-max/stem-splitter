"""Stem Splitter by KCTW: backend API.

Endpoint: /split  (audio file, overlap, format) -> (vocals file, instrumental file)
Runs on whatever hardware the server gives it.
"""
import os
import tempfile

# On Hugging Face ZeroGPU, `spaces` must load before torch and lends a GPU to each split.
try:
    import spaces
    on_gpu = spaces.GPU(duration=110)
except ImportError:
    def on_gpu(fn):
        return fn

import gradio as gr
from audio_separator.separator import Separator

MODEL_FILE = "mel_band_roformer_vocals_fv4_gabox.ckpt"
MODEL_DIR = "/tmp/stem-models"
MAX_OVERLAP = 16


def _separator(overlap, fmt, out_dir):
    sep = Separator(
        model_file_dir=MODEL_DIR,
        output_dir=out_dir,
        output_format=fmt,
        mdxc_params={
            "segment_size": 256,
            "override_model_segment_size": False,
            "batch_size": 1,
            "overlap": overlap,
            "pitch_shift": 0,
        },
    )
    sep.load_model(model_filename=MODEL_FILE)
    return sep


@on_gpu
def split(audio_path, overlap=8, fmt="WAV"):
    if not audio_path:
        raise gr.Error("Add a song first.")
    overlap = int(overlap)
    if overlap < 2 or overlap > MAX_OVERLAP:
        raise gr.Error("Overlap must be between 2 and %d." % MAX_OVERLAP)
    fmt = fmt if fmt in ("WAV", "MP3", "FLAC") else "WAV"
    os.makedirs(MODEL_DIR, exist_ok=True)
    out_dir = tempfile.mkdtemp(prefix="stems-")
    sep = _separator(overlap, fmt, out_dir)
    names = sep.separate(audio_path)
    paths = [n if os.path.isabs(n) else os.path.join(out_dir, n) for n in names]
    vocals = next((p for p in paths if "(Vocals)" in p), None)
    inst = next((p for p in paths if "(Instrumental)" in p), None)
    if not vocals or not inst:
        raise gr.Error("Both stems did not come back.")
    return vocals, inst


# Fetch the model at start-up, so downloading it never uses up GPU time.
if os.environ.get("SPACE_ID"):
    os.makedirs(MODEL_DIR, exist_ok=True)
    _separator(8, "WAV", tempfile.gettempdir())

with gr.Blocks(title="Stem Splitter by KCTW") as demo:
    gr.Markdown("# Stem Splitter\nby KCTW")
    a = gr.Audio(type="filepath", label="Song")
    o = gr.Slider(2, MAX_OVERLAP, value=8, step=1, label="Overlap")
    f = gr.Dropdown(["WAV", "FLAC", "MP3"], value="WAV", label="Format")
    b = gr.Button("Split")
    v = gr.File(label="Vocals")
    i = gr.File(label="Instrumental")
    b.click(split, [a, o, f], [v, i], api_name="split")

demo.queue(max_size=8)
if __name__ == "__main__":
    demo.launch()
