"""Original score, composed per scene from the storyboard's `music:` cues.

Notes are generated here (so the company owns the composition and there is no Content ID exposure), then played
through FluidR3_GM (MIT licence) and a synthetic hall. Deterministic: same cue + length = same music.
Storyboard: `music: {mood: tension, level: -2}` starts a cue; `music: hold` (or nothing) continues it; `music: none` stops."""
from __future__ import annotations
import random, subprocess
import mido, numpy as np, soundfile as sf
from .config import Production, digest

SR = 48000
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
# mood: bpm, root (MIDI), progression as (semitones from root, quality), layers
M, m = (0, 4, 7), (0, 3, 7)
MOODS = {
    "dread":     dict(bpm=54, root=38, prog=[(0, m), (0, m), (-4, M), (1, M)], layers="drone low_strings bell"),
    "tension":   dict(bpm=84, root=38, prog=[(0, m), (-4, M), (-2, M), (0, m)], layers="drone ostinato low_strings pulse"),
    "fire":      dict(bpm=104, root=36, prog=[(0, m), (0, m), (3, M), (2, M)], layers="ostinato trem low_strings timp brass"),
    "elegy":     dict(bpm=60, root=41, prog=[(0, m), (-4, M), (3, M), (-2, M)], layers="piano strings cello"),
    "clockwork": dict(bpm=96, root=40, prog=[(0, m), (5, m), (-2, M), (3, M)], layers="pizz harp bass_pizz piano_hi"),
    "voyage":    dict(bpm=76, root=43, prog=[(0, m), (3, M), (-2, M), (5, M)], layers="harp strings cello horn"),
    "panic":     dict(bpm=126, root=37, prog=[(0, m), (1, M), (0, m), (-2, M)], layers="ostinato trem pulse timp low_strings"),
    "resolve":   dict(bpm=66, root=43, prog=[(0, M), (-3, m), (5, M), (7, M)], layers="piano strings horn cello"),
    "wonder":    dict(bpm=70, root=41, prog=[(0, M), (4, m), (5, M), (0, M)], layers="harp strings piano_hi"),
}
PROG = dict(drone=43, low_strings=48, bell=14, ostinato=48, pulse=45, trem=44, timp=47, brass=61, piano=0, strings=49, cello=42, pizz=45,
            harp=46, bass_pizz=32, piano_hi=0, horn=60)
PAN = dict(drone=64, low_strings=74, bell=40, ostinato=48, pulse=80, trem=36, timp=64, brass=84, piano=56, strings=52, cello=78, pizz=44, harp=88,
           bass_pizz=66, piano_hi=70, horn=40)


def _voicing(ch, lo, hi):
    out = []
    for n in range(lo, hi):
        if (n - ch[0]) % 12 in ch[1]:
            out.append(n)
    return out


def compose(mood, seconds, seed=0):
    """-> list of (layer, start s, length s, note, velocity)"""
    c, rnd = MOODS[mood], random.Random(f"{mood}{seed}")
    beat = 60 / c["bpm"]
    bars = max(1, round(seconds / (beat * 4)))
    beat = seconds / (bars * 4)  # stretch so the cue ends exactly on a bar line
    ev, layers = [], c["layers"].split()
    mel = None
    for b in range(bars):
        t0, last = b * 4 * beat, b == bars - 1
        off, q = c["prog"][0] if last else c["prog"][(b if bars < 8 else b // 2) % 4]
        ch = (c["root"] + off, q)
        build = min(1.0, 0.45 + 0.55 * b / max(1, bars * 0.6))  # intensity arc
        active = layers[: max(1, round(len(layers) * min(1, 0.4 + b / max(3, bars * 0.45))))]
        v = lambda x: int(max(18, min(112, x * (0.62 + 0.38 * build) + rnd.uniform(-4, 4))))
        for L in active:
            if L == "drone":
                ev += [(L, t0, 4 * beat * 1.05, ch[0] - 12, v(62)), (L, t0, 4 * beat * 1.05, ch[0], v(48))]
            elif L == "low_strings":
                for n in _voicing(ch, 48, 62)[:3]:
                    ev.append((L, t0, 4 * beat * 1.04, n, v(54)))
            elif L == "strings":
                for n in _voicing(ch, 55, 74)[:4]:
                    ev.append((L, t0 + rnd.uniform(0, .04), 4 * beat * 1.05, n, v(50)))
            elif L == "bell" and b % 2 == 0:
                ev.append((L, t0 + beat * 2, 4 * beat, ch[0] + 36 + rnd.choice(ch[1]), v(38)))
            elif L == "ostinato" and not last:
                p = _voicing(ch, 50, 70)
                pat = [0, 2, 1, 2, 3, 2, 1, 2] if len(p) > 3 else [0, 1, 2, 1] * 2
                for i in range(8):
                    ev.append((L, t0 + i * beat / 2, beat * 0.32, p[pat[i] % len(p)], v(66 if i % 4 == 0 else 50)))
            elif L == "pulse" and not last:
                for i in range(8):
                    ev.append((L, t0 + i * beat / 2, beat * 0.3, ch[0] + 12, v(70 if i % 4 == 0 else 46)))
            elif L == "trem":
                for n in _voicing(ch, 60, 78)[:3]:
                    ev.append((L, t0, 4 * beat, n, v(46)))
            elif L == "timp":
                for i in ([0, 3, 3.5] if b % 2 else [0]):
                    ev.append((L, t0 + i * beat, beat, ch[0] if ch[0] >= 36 else ch[0] + 12, v(80)))
            elif L == "brass" and b % 2 == 0:
                for n in _voicing(ch, 48, 62)[:3]:
                    ev.append((L, t0, 3.5 * beat, n, v(48)))
            elif L == "horn" and b % 2 == 1:
                ev.append((L, t0, 3.8 * beat, _voicing(ch, 55, 67)[0], v(50)))
            elif L == "piano":
                ev.append((L, t0, 4 * beat, ch[0], v(50)))
                for i, n in enumerate((_voicing(ch, 60, 80)[:4] * 2)[:1 if last else 4]):
                    ev.append((L, t0 + (i + .5) * beat, 2.5 * beat, n, v(44)))
            elif L == "piano_hi" and not last:
                for i in rnd.sample(range(8), 3):
                    ev.append((L, t0 + i * beat / 2, 2 * beat, rnd.choice(_voicing(ch, 74, 90)), v(36)))
            elif L == "pizz":
                p = _voicing(ch, 57, 76)
                for i in ([0] if last else [0, 1.5, 2, 3, 3.5]):
                    ev.append((L, t0 + i * beat, beat * .5, p[(int(i * 2) + b) % len(p)], v(62)))
            elif L == "bass_pizz":
                for i in ([0] if last else [0, 2]):
                    ev.append((L, t0 + i * beat, beat, ch[0] + (7 if i and q is M else 0), v(70)))
            elif L == "harp":
                p = _voicing(ch, 52, 84)
                for i in range(1 if last else 8):
                    ev.append((L, t0 + i * beat / 2, 1.5 * beat, p[i if i < 5 else 8 - i], v(50)))
            elif L == "cello":
                cand = _voicing(ch, 48, 65)
                mel = min(cand, key=lambda n: (abs(n - (mel or 57) - rnd.choice([-2, 2, 3])), n))
                ev.append((L, t0, 2.9 * beat, mel, v(58)))
                if not last and b % 2:
                    ev.append((L, t0 + 3 * beat, beat, mel + rnd.choice([-2, 2]) if (mel - ch[0]) % 12 else mel, v(48)))
    return ev


def _render(ev, seconds, wav):
    names = sorted({e[0] for e in ev})
    chan = {n: i if i < 9 else i + 1 for i, n in enumerate(names)}
    mid = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    msgs = [(0, mido.Message("program_change", channel=chan[n], program=PROG[n])) for n in names]
    msgs += [(0, mido.Message("control_change", channel=chan[n], control=10, value=PAN[n])) for n in names]
    msgs += [(0, mido.Message("control_change", channel=chan[n], control=91, value=70)) for n in names]
    for L, s, d, n, v in ev:
        msgs += [(s, mido.Message("note_on", channel=chan[L], note=n, velocity=v)), (s + d, mido.Message("note_off", channel=chan[L], note=n))]
    msgs.sort(key=lambda x: (x[0], x[1].type != "note_off"))
    t = 0
    for s, mm in msgs:  # default tempo: 480 ticks = 0.5 s
        k = round(s * 960); tr.append(mm.copy(time=max(0, k - t))); t = max(t, k)
    tr.append(mido.MetaMessage("end_of_track", time=960 * 4))
    mid.save(str(wav) + ".mid")
    subprocess.run(["fluidsynth", "-ni", "-q", "-r", str(SR), "-g", "0.6", "-F", str(wav), "-T", "wav", "-O", "float", SF2, str(wav) + ".mid"], check=True, capture_output=True)


def hall(x, secs=2.6, wet=0.28, seed=7):
    from scipy.signal import fftconvolve, butter, sosfilt
    r = np.random.default_rng(seed)
    n = int(secs * SR); t = np.arange(n) / SR
    ir = r.standard_normal((n, 2)) * np.exp(-5.2 * t / secs)[:, None] * np.minimum(1, t / 0.02)[:, None]
    ir = sosfilt(butter(2, [180, 5200], "band", fs=SR, output="sos"), ir, axis=0)
    ir /= np.sqrt((ir ** 2).sum(0))
    w = np.stack([fftconvolve(x[:, i], ir[:, i])[: len(x)] for i in (0, 1)], 1)
    return x * (1 - wet) + w * wet


def cues(tl):
    out, cur = [], None
    for sc in tl["scenes"]:
        mu, t = sc.get("music"), sc["start"]
        if mu in (None, "hold"):
            continue
        if cur:
            cur["end"] = t; out.append(cur); cur = None
        if mu != "none":
            mu = {"mood": mu} if isinstance(mu, str) else mu
            cur = {**mu, "start": t + float(mu.get("delay", 0))}
    if cur:
        cur["end"] = tl["duration"]; out.append(cur)
    return out


def build(prod: Production, tl):
    n = int((tl["duration"] + 0.01) * SR)
    mix, d = np.zeros((n + SR * 8, 2), np.float32), prod.build / "music"
    d.mkdir(parents=True, exist_ok=True)
    cs = cues(tl)
    for i, c in enumerate(cs):
        L = c["end"] - c["start"]
        p = d / f"{digest(c['mood'], round(L, 2), c.get('seed', i), open(__file__, 'rb').read())}.wav"
        if not p.exists():
            tmp = p.with_suffix(".part.wav"); _render(compose(c["mood"], L, c.get("seed", i)), L, tmp)
            x, sr = sf.read(tmp, dtype="float32", always_2d=True)
            x = hall(x)
            rms = np.sqrt((x ** 2).mean()) + 1e-9
            sf.write(tmp, x * (0.07 / rms), SR, subtype="FLOAT"); tmp.replace(p)
        x, _ = sf.read(p, dtype="float32", always_2d=True)
        x = x[: int((L + 2.5) * SR)] * 10 ** (float(c.get("level", 0)) / 20)
        fi, fo = int(min(1.2, L / 4) * SR), int(2.5 * SR)
        x[:fi] *= np.linspace(0, 1, fi)[:, None] ** 1.5
        x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
        s = int(c["start"] * SR); e = min(len(mix), s + len(x))
        mix[s:e] += x[: e - s]
    print(f"music: {len(cs)} cues")
    return mix[:n]
