"""Stem Splitter backend: Gabox Mel-Band Roformer FV4 behind a Gradio API.

Endpoint: /split  (audio file, overlap, format) -> (vocals file, instrumental file)
Runs on whatever the Space gives it: CPU on the free tier, GPU if you switch the hardware.
"""
import os
import shutil
import tempfile

import gradio as gr
from audio_separator.separator import Separator

MODEL_FILE = "mel_band_roformer_vocals_fv4_gabox.ckpt"
MODEL_DIR = "/tmp/stem-models"
MAX_OVERLAP = 16  # the reel recommends 8-16
_cache = {}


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
        raise gr.Error("The model did not return both stems.")
    return vocals, inst


with gr.Blocks(title="Stem Splitter") as demo:
    gr.Markdown("# Stem Splitter\nGabox Mel-Band Roformer FV4. Overlap 8 by default.")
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
