(function () {
  const $ = id => document.getElementById(id);
  const fileEl = $("file"), go = $("go"), statusEl = $("status"), backendEl = $("backend");
  let picked = null, timer = null;

  backendEl.value = localStorage.getItem("stemBackend") || window.STEM_BACKEND;
  backendEl.addEventListener("change", () => localStorage.setItem("stemBackend", backendEl.value.trim()));

  fileEl.addEventListener("change", () => {
    picked = fileEl.files[0] || null;
    $("dropText").textContent = picked ? picked.name : "Pick a song";
    $("drop").classList.toggle("has", !!picked);
    go.disabled = !picked;
  });

  function say(msg, err) { statusEl.textContent = msg; statusEl.className = err ? "err" : ""; }

  async function download(url, name) {
    const r = await fetch(url);
    if (!r.ok) throw new Error("Could not fetch " + name);
    const blob = await r.blob();
    return URL.createObjectURL(blob);
  }

  function stemName(url, which) {
    const ext = (decodeURIComponent(url).match(/\.(wav|flac|mp3)(\?|$)/i) || [, "wav"])[1].toLowerCase();
    return which + "." + ext;
  }

  async function run() {
    const base = backendEl.value.trim().replace(/\/+$/, "");
    if (!base || base.includes("REPLACE_ME")) { say("Splitting isn't available yet. Check back soon.", true); return; }
    const overlap = parseInt($("overlap").value, 10);
    if (!(overlap >= 2 && overlap <= 16)) { say("Overlap must be 2 to 16.", true); return; }
    const fmt = $("fmt").value;

    go.disabled = true; $("out").hidden = true;
    const t0 = Date.now();
    timer = setInterval(() => { const s = Math.floor((Date.now() - t0) / 1000); say("Working... " + Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") + ". Keep this page open."); }, 500);

    try {
      say("Uploading...");
      const fd = new FormData(); fd.append("files", picked, picked.name);
      const up = await fetch(base + "/gradio_api/upload", { method: "POST", body: fd });
      if (!up.ok) throw new Error("Upload failed (" + up.status + ")");
      const path = (await up.json())[0];

      const call = await fetch(base + "/gradio_api/call/split", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ data: [{ path, meta: { _type: "gradio.FileData" }, orig_name: picked.name }, overlap, fmt] })
      });
      if (!call.ok) throw new Error("Could not start (" + call.status + ")");
      const { event_id } = await call.json();

      const res = await fetch(base + "/gradio_api/call/split/" + event_id);
      const reader = res.body.getReader(), dec = new TextDecoder();
      let buf = "", ev = "", result = null, errMsg = null;
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let i;
        while ((i = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, i).replace(/\r$/, ""); buf = buf.slice(i + 1);
          if (line.startsWith("event:")) ev = line.slice(6).trim();
          else if (line.startsWith("data:")) {
            const d = line.slice(5).trim();
            if (ev === "complete") result = JSON.parse(d);
            else if (ev === "error") errMsg = d === "null" ? "The server hit an error." : d;
          }
        }
      }
      if (errMsg) throw new Error(errMsg);
      if (!result || result.length < 2) throw new Error("No stems came back.");

      const [v, ins] = result;
      const vu = await download(v.url, "vocals"), iu = await download(ins.url, "instrumental");
      $("aV").src = vu; $("aI").src = iu;
      const base0 = picked.name.replace(/\.[^.]+$/, "");
      $("dV").href = vu; $("dV").download = base0 + " - vocals." + stemName(v.url, "x").split(".")[1];
      $("dI").href = iu; $("dI").download = base0 + " - instrumental." + stemName(ins.url, "x").split(".")[1];
      $("out").hidden = false;
      say("Done.");
    } catch (e) {
      say(e.message || String(e), true);
    } finally {
      clearInterval(timer); go.disabled = !picked;
    }
  }

  go.addEventListener("click", run);
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
