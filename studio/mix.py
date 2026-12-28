"""Place narration, music and effects on the timeline, duck music under speech, master to YouTube loudness."""
from __future__ import annotations
import json, re, subprocess
import numpy as np, soundfile as sf
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, sosfilt
from . import music, sfx
from .config import Production, digest, file_sha, read_json, run, write_json

SR = 48000
TARGET_LUFS, TARGET_TP = -14.0, -1.0


def _voice_chain(x):
    """High-pass, soft compression, a little body and presence."""
    x = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), x)
    env = np.sqrt(sosfilt(butter(1, 12, "low", fs=SR, output="sos"), x ** 2).clip(1e-10))
    thr = 0.09
    g = np.where(env > thr, (env / thr) ** (1 / 2.4 - 1), 1.0)
    x = x * g
    x = x + 0.16 * sosfilt(butter(1, [2500, 5200], "band", fs=SR, output="sos"), x) + 0.10 * sosfilt(butter(1, [130, 260], "band", fs=SR, output="sos"), x)
    return (x * 0.5 / (np.abs(x).max() + 1e-9)).astype(np.float32)


def loudness(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    return json.loads(re.search(r"\{[^{}]+\}\s*$", r.stderr.strip())[0])


def key(prod, tl):
    """Everything the mix is made from, so a master can be recognised as out of date."""
    idx = read_json(prod.dir / "audio" / "narration" / "index.json", {})
    return digest(tl["duration"], [[s["start"], s["segs"], s["sfx"], s["music"]] for s in tl["scenes"]], idx)


def build(prod: Production, tl):
    n = int(round(tl["duration"] * SR))
    voice, fx = np.zeros(n, np.float32), np.zeros((n, 2), np.float32)
    nar = prod.dir / "audio" / "narration"
    for sc in tl["scenes"]:
        for sid, s in sc["segs"].items():
            x, _ = sf.read(nar / f"{sid}.wav", dtype="float32")
            i = int((sc["start"] + s) * SR); e = min(n, i + len(x)); voice[i:e] += x[: e - i]
        for q in sc["sfx"]:
            x = sfx.get(q["id"], q.get("dur")) * 10 ** ((float(q.get("gain", 0)) - 14) / 20)
            i = int((sc["start"] + q["at"] / tl["fps"]) * SR); e = min(n, i + len(x))
            if e > i:
                p = float(q.get("pan", 0)); fx[i:e] += x[: e - i, None] * np.array([min(1, 1 - p), min(1, 1 + p)])
    voice = _voice_chain(voice)
    fx = music.hall(fx, 1.4, 0.18, 9).astype(np.float32)
    mus = music.build(prod, tl)[:n]
    # Duck: speech presence, held through short gaps, 60 ms attack / ~450 ms release.
    hop = 480
    lev = np.sqrt(np.add.reduceat(voice ** 2, np.arange(0, n, hop)) / hop)
    on = maximum_filter1d((lev > 0.008).astype(np.float32), 45)
    g, y = np.zeros_like(on), 0.0
    for i, v in enumerate(on):
        y += (v - y) * (0.16 if v > y else 0.022); g[i] = y
    gain = np.interp(np.arange(n), np.arange(len(g)) * hop, 10 ** ((-2.5 - 12.5 * g) / 20)).astype(np.float32)
    mus = mus * gain[:, None]
    fxg = np.interp(np.arange(n), np.arange(len(g)) * hop, 10 ** ((-4.5 * g) / 20)).astype(np.float32)
    fx = fx * fxg[:, None]
    out = prod.dir / "audio" / "stems"; out.mkdir(parents=True, exist_ok=True)
    vs = np.stack([voice, voice], 1)
    for k, x in (("narration", vs), ("music", mus), ("sfx", fx)):
        sf.write(out / f"{k}.flac", np.clip(x, -1, 1), SR, subtype="PCM_24")
    raw = prod.build / "premaster.wav"
    x = vs + mus + fx
    sf.write(raw, x, SR, subtype="FLOAT")
    # Master: static gain to target, then a 4x-oversampled limiter. No pumping, unlike dynamic loudnorm.
    master, g = prod.build / "master.wav", TARGET_LUFS - float(loudness(raw)["input_i"])
    for _ in range(3):
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
             f"volume={g}dB,aresample=192000,alimiter=limit={10**((TARGET_TP-0.5)/20):.4f}:attack=4:release=80:level=false,aresample={SR}", "-c:a", "pcm_s24le", master])
        m = loudness(master); d = TARGET_LUFS - float(m["input_i"])
        if abs(d) < 0.2:
            break
        g += d
    # Masking happens in the speech band, so compare there: a 40 Hz rumble is loud but does not hide words.
    band = butter(2, [250, 5000], "band", fs=SR, output="sos")
    sp = np.repeat(lev > 0.02, hop)[:n]
    ratio = 20 * np.log10(np.sqrt((sosfilt(band, voice)[sp] ** 2).mean()) / (np.sqrt((sosfilt(band, (mus + fx).mean(1))[sp] ** 2).mean()) + 1e-9))
    rep = {"integrated_lufs": float(m["input_i"]), "true_peak_db": float(m["input_tp"]), "lra": float(m["input_lra"]), "speech_to_bed_db": round(float(ratio), 1), "key": key(prod, tl), "master_sha256": file_sha(master)}
    write_json(prod.build / "mix.json", rep)
    print("mix:", rep)
