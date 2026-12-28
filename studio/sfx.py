"""Synthesised sound design. Everything is generated here, so there is nothing to license."""
from __future__ import annotations
import functools
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _n(d, seed=1):
    return np.random.default_rng(seed).standard_normal(int(d * SR))


def _bp(x, lo, hi, o=2):
    if lo <= 0:
        return sosfilt(butter(o, hi, "low", fs=SR, output="sos"), x)
    return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)


def _t(d):
    return np.arange(int(d * SR)) / SR


def rumble(dur=8):
    t = _t(dur); env = np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / (dur * 0.45)) ** 1.4
    wob = 0.65 + 0.35 * np.sin(2 * np.pi * 3.1 * t + 2 * np.sin(2 * np.pi * .7 * t))
    low = _bp(_n(dur, 1), 18, 75, 3) * 5
    rat = _bp(_n(dur, 2), 900, 4200) * (np.maximum(0, _bp(np.abs(_n(dur, 3)), 0, 14, 1) - .78) * 5) * .5
    return (low * wob + _bp(_n(dur, 4), 90, 300) * .7 * wob + rat) * env


def boom(dur=3.2):
    t = _t(dur); f = 38 + 60 * np.exp(-t * 11)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.1) + _bp(_n(dur, 5), 30, 900) * np.exp(-t * 14) * .8


def blast(dur=4.0):
    t = _t(dur)
    return _bp(_n(dur, 6), 25, 420) * np.exp(-t * 1.9) * 2.2 + _bp(_n(dur, 7), 300, 5000) * np.exp(-t * 22) + boom(dur) * .9


def fire(dur=10):
    r = np.random.default_rng(8); t = _t(dur)
    x = _bp(_n(dur, 9), 60, 480) * (0.7 + .3 * np.sin(2 * np.pi * .4 * t)) * .9 + _bp(_n(dur, 10), 1500, 7000) * .05
    for _ in range(int(dur * 16)):  # crackle
        i, L = r.integers(0, len(x) - 4000), r.integers(120, 1600)
        x[i:i + L] += r.standard_normal(L) * np.exp(-np.arange(L) / (L / 6)) * r.uniform(.15, .95)
    e = np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.4)
    return x * e


def whoosh(dur=0.9):
    t = _t(dur); e = np.sin(np.pi * t / dur) ** 2.4; x = _n(dur, 11)
    a, b = _bp(x, 200, 1200), _bp(x, 900, 5000); k = t / dur
    return (a * (1 - k) + b * k) * e


def stamp(dur=0.5):
    t = _t(dur)
    return np.sin(2 * np.pi * (95 - 60 * t) * t) * np.exp(-t * 28) * 1.2 + _bp(_n(dur, 12), 300, 2600) * np.exp(-t * 60) * .9


def paper(dur=0.55):
    t = _t(dur); e = np.sin(np.pi * t / dur) ** 1.2 * (0.5 + .5 * np.abs(np.sin(2 * np.pi * 7 * t)))
    return _bp(_n(dur, 13), 1800, 9000) * e * .5


def telegraph(dur=2.6):
    r = np.random.default_rng(14); x = np.zeros(int(dur * SR)); p = 0.05
    while p < dur - .3:
        L = r.choice([.05, .05, .13])
        for k, g in ((p, 1), (p + L, .6)):
            i = int(k * SR); c = np.arange(900)
            x[i:i + 900] += g * np.sin(2 * np.pi * 2300 * c / SR) * np.exp(-c / 70) + g * .6 * np.sin(2 * np.pi * 860 * c / SR) * np.exp(-c / 160)
        p += L + r.choice([.05, .05, .16])
    return x


def tick(dur=0.12):
    t = _t(dur)
    return (np.sin(2 * np.pi * 2800 * t) * .4 + np.sin(2 * np.pi * 1150 * t)) * np.exp(-t * 95)


def clock(dur=6):
    x = np.zeros(int(dur * SR)); a = tick()
    for i in range(int(dur / .5)):
        s = int(i * .5 * SR); x[s:s + len(a)] += a * (1 if i % 2 else .7)
    return x


def coins(dur=1.4):
    r = np.random.default_rng(15); x = np.zeros(int(dur * SR))
    for k in range(11):
        i = int((r.uniform(0, .55) * SR)); c = np.arange(len(x) - i) / SR; f = r.uniform(3100, 6400)
        x[i:] += (np.sin(2 * np.pi * f * c) + .6 * np.sin(2 * np.pi * f * 1.51 * c)) * np.exp(-c * r.uniform(9, 20)) * r.uniform(.15, .5)
    return x


def horn(dur=3.6):
    t = _t(dur); e = np.minimum(1, t / .35) * np.minimum(1, (dur - t) / .9)
    return _bp(sum(np.sin(2 * np.pi * f * k * t) / k for f in (87.3, 110.2) for k in range(1, 9)), 60, 900) * e * .4


def sea(dur=10):
    t = _t(dur); e = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 1.8)
    return (_bp(_n(dur, 16), 120, 900) * (.55 + .45 * np.sin(2 * np.pi * .14 * t)) + _bp(_n(dur, 17), 1500, 5000) * .1) * e


def wind(dur=10):
    t = _t(dur); e = np.minimum(1, t / 2) * np.minimum(1, (dur - t) / 2)
    a, b = _bp(_n(dur, 18), 180, 520), _bp(_n(dur, 19), 500, 1100); k = .5 + .5 * np.sin(2 * np.pi * .11 * t)
    return (a * k + b * (1 - k) * .5) * e


def crowd(dur=8):
    """Low wall of voices: formant-filtered noise bursts, for distance only."""
    r = np.random.default_rng(20); x = np.zeros(int(dur * SR)); t = _t(dur)
    for i in range(int(dur * 26)):
        L = r.uniform(.12, .4); s = int(r.uniform(0, dur - L) * SR); f0 = r.uniform(90, 230); c = _t(L)
        v = np.sign(np.sin(2 * np.pi * f0 * c * (1 + .04 * np.sin(5 * c)))) * np.sin(np.pi * c / L) ** 1.3
        x[s:s + len(v)] += _bp(v, f := r.uniform(350, 900), f * 1.8, 1) * r.uniform(.1, .5)
    return _bp(x, 200, 2200) * np.minimum(1, t / 1) * np.minimum(1, (dur - t) / 1.5)


def streetcar(dur=1.8):
    t = _t(dur); x = np.zeros(len(t))
    for s in (0, .42):
        i = int(s * SR); c = t[: len(t) - i]
        x[i:] += sum(a * np.sin(2 * np.pi * f * c) * np.exp(-c * d) for f, a, d in ((1180, 1, 4), (2370, .5, 7), (3420, .25, 11)))
    return x * .5


LIB = {k: v for k, v in dict(globals()).items() if callable(v) and not k.startswith("_") and k not in ("butter", "sosfilt")}


@functools.lru_cache(None)
def get(name, dur=None):
    x = LIB[name](dur) if dur else LIB[name]()
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)
