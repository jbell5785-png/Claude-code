"""Visual plates: turn archival stills and film into graded, moving 1080p clips that Remotion composites on.

kinds
  photo     camera move over a still, from one framing to another
  parallax  the same move, with monocular depth so near objects travel further than far ones (2.5D)
  film      an excerpt of archive film: crop, speed, de-flicker, grade
A framing is {x, y, w}: centre (0..1 of the image) and width (fraction of the image width)."""
from __future__ import annotations
import multiprocessing, os, subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2, numpy as np
from .config import CACHE, MODELS, digest

LOOKS = {  # (shadow RGB, highlight RGB, contrast, tint strength)
    "bone": ((10, 11, 14), (244, 236, 220), 1.12, 1.0),
    "cold": ((8, 12, 20), (222, 232, 238), 1.12, 1.0),
    "ember": ((14, 7, 5), (255, 214, 170), 1.18, 1.0),
    "none": (None, None, 1.0, 0.0),
}


def ease(t, kind="inout"):
    t = np.clip(t, 0, 1)
    if kind == "linear":
        return t
    if kind == "out":
        return 1 - (1 - t) ** 2.2
    # Mostly linear with soft ends, so a cut never lands on a dead-still frame.
    return 0.25 * t + 0.75 * (t * t * (3 - 2 * t))


def _lut(look, gamma=1.0):
    lo, hi, c, k = LOOKS[look]
    x = np.linspace(0, 1, 256) ** gamma
    x = np.clip((x - 0.5) * c + 0.5, 0, 1)
    if lo is None:
        return np.stack([x * 255] * 3, -1).astype(np.uint8)[:, ::-1]
    lo, hi = np.array(lo, float), np.array(hi, float)
    return (lo + (hi - lo) * x[:, None]).clip(0, 255).astype(np.uint8)[:, ::-1]  # BGR


def grade(img, look, gamma=1.0):
    if look == "none":
        return img
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    lut = _lut(look, gamma)
    return cv2.merge([cv2.LUT(g, lut[:, i].copy()) for i in range(3)])


def load_still(path, crop=None, levels=True):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"unreadable image {path}")
    if crop:  # normalised x0,y0,x1,y1: trims scan borders and captions
        h, w = img.shape[:2]
        img = img[int(crop[1] * h):int(crop[3] * h), int(crop[0] * w):int(crop[2] * w)]
    if levels:
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        lo, hi = np.percentile(g, [0.5, 99.5])
        img = np.clip((img.astype(np.float32) - lo) * 255 / max(20, hi - lo), 0, 255).astype(np.uint8)
    return img


def depth_map(path, img):
    """Relative depth, 0 far .. 1 near. Depth Anything V2 Small (Apache-2.0). Cached."""
    d = CACHE / "depth"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{digest(img.shape, img.tobytes())}.png"
    if p.exists():
        return cv2.imread(str(p), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    import onnxruntime as ort
    s = ort.InferenceSession(str(MODELS / "depth_anything_v2_small.onnx"), providers=["CPUExecutionProvider"])
    h, w = img.shape[:2]
    k = 518 / min(h, w)
    size = (round(w * k / 14) * 14, round(h * k / 14) * 14)
    x = cv2.cvtColor(cv2.resize(img, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    y = s.run(None, {s.get_inputs()[0].name: x})[0].squeeze()
    lo, hi = np.percentile(y, [1, 99])
    y = np.clip((y - lo) / (hi - lo), 0, 1).astype(np.float32)
    tmp = p.with_suffix(".part.png"); cv2.imwrite(str(tmp), (y * 65535).astype(np.uint16)); tmp.replace(p)
    return y


class Writer:
    def __init__(self, out, size, fps, crf=15, vf=None):
        self.tmp, self.out = Path(f"{out}.{os.getpid()}.part.mp4"), Path(out)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-"]
        if vf:
            cmd += ["-vf", vf]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-g", "12",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "2", str(self.tmp)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, f):
        self.p.stdin.write(f.tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait():
            raise RuntimeError(f"encode failed: {self.out}")
        self.tmp.replace(self.out)


def still_clip(path, out, frames, fps, size, cfg):
    W, H = size
    img = load_still(path, cfg.get("crop"), cfg.get("levels", True))
    h, w = img.shape[:2]
    a = {"x": .5, "y": .5, "w": 1.0, **(cfg.get("from") or {})}
    b = {**a, **(cfg.get("to") or {})}

    def clamp(r):  # keep the frame inside the picture
        ww = min(r["w"], 1.0, (h * W / H) / w)
        hh = ww * w * H / W / h
        return {"w": ww, "x": min(max(r["x"], ww / 2), 1 - ww / 2), "y": min(max(r["y"], hh / 2), 1 - hh / 2)}
    a, b = clamp(a), clamp(b)
    # Work at a scale where the tightest framing is ~1:1, to avoid aliasing on huge scans.
    k = min(1.0, W * 1.15 / (min(a["w"], b["w"]) * w))
    if k < 1:
        img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]
    img = grade(img, cfg.get("look", "bone"), cfg.get("gamma", 1.0))
    par = cfg.get("kind") == "parallax"
    amt = float(cfg.get("depth", 1.0))
    if par:
        d = depth_map(path, load_still(path, cfg.get("crop"), cfg.get("levels", True)))
        d = cv2.resize(d, (w, h), interpolation=cv2.INTER_LINEAR)
        r = max(3, int(w * 0.004)) | 1
        d = cv2.GaussianBlur(cv2.dilate(d, np.ones((r, r))), (0, 0), r * 0.8)
        mid = float(np.median(d))
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    wr = Writer(out, size, fps)
    for i in range(frames):
        t = float(ease(i / max(1, frames - 1), cfg.get("ease", "inout")))
        ww = np.exp(np.log(a["w"]) * (1 - t) + np.log(b["w"]) * t)  # constant perceived zoom speed
        cx, cy = a["x"] + (b["x"] - a["x"]) * t, a["y"] + (b["y"] - a["y"]) * t
        s = ww * w / W
        f32 = np.float32
        mx, my = (gx - W / 2) * f32(s) + f32(cx * w), (gy - H / 2) * f32(s) + f32(cy * h)
        if par:
            u = t - 0.5  # neutral mid-shot, so distortion is split across both ends
            dx = np.clip((b["x"] - a["x"]) * w, -.06 * w, .06 * w) * u * 0.55 * amt + cfg.get("sway", 0.012) * w * u * amt
            z = 0.07 * u * amt * (1 if b["w"] <= a["w"] else -1)
            px, py = mx, my
            for _ in range(4):
                q = cv2.remap(d, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - f32(mid)
                px = mx + q * f32(dx) - (mx - f32(cx * w)) * q * f32(z)
                py = my - (my - f32(cy * h)) * q * f32(z)
            mx, my = px, py
        wr.write(cv2.remap(img, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101))
    wr.close()


def film_clip(path, out, frames, fps, size, cfg):
    """cfg: in (seconds), speed (1 = source rate), zoom, x, y (crop anchor 0..1), look, gamma, reverse."""
    W, H = size
    sp, z = float(cfg.get("speed", 1.0)), float(cfg.get("zoom", 1.0))
    need = frames / fps * sp + 0.6
    crop = cfg.get("crop")  # normalised x0,y0,x1,y1 of the clean picture area
    f = []
    if crop:
        f.append(f"crop=iw*{crop[2]-crop[0]}:ih*{crop[3]-crop[1]}:iw*{crop[0]}:ih*{crop[1]}")
    f += ["yadif=deint=interlaced", f"setpts=(PTS-STARTPTS)/{sp}", f"fps={fps}"]
    if cfg.get("deflicker", True):
        f.append("deflicker=size=7:mode=am")
    f.append(f"hqdn3d={cfg.get('denoise', '2:1.5:5:5')}")
    f.append(f"scale='if(gt(a,{W/H}),-2,{int(W*z)//2*2})':'if(gt(a,{W/H}),{int(H*z)//2*2},-2)':flags=lanczos,setsar=1")
    f.append(f"crop={W}:{H}:(iw-{W})*{cfg.get('x', .5)}:(ih-{H})*{cfg.get('y', .5)}")
    f.append(f"unsharp=5:5:{cfg.get('sharpen', 0.5)}:5:5:0,format=bgr24")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(cfg.get("in", 0)), "-t", str(need), "-i", str(path), "-an", "-vf", ",".join(f),
                          "-f", "rawvideo", "-threads", "2", "-"], stdout=subprocess.PIPE)
    lut = None if cfg.get("look", "bone") == "none" else _lut(cfg.get("look", "bone"), cfg.get("gamma", 1.0))
    wr, n, buf = Writer(out, size, fps), 0, []
    lo, hi = None, None
    while n < frames:
        raw = p.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        g = cv2.cvtColor(np.frombuffer(raw, np.uint8).reshape(H, W, 3), cv2.COLOR_BGR2GRAY)
        l, u = np.percentile(g[::8, ::8], [1, 99])
        lo, hi = (l, u) if lo is None else (lo * .95 + l * .05, hi * .95 + u * .05)  # slow auto-levels
        g = np.clip((g.astype(np.float32) - lo) * 245 / max(40, hi - lo) + 4, 0, 255).astype(np.uint8)
        fr = cv2.merge([g] * 3) if lut is None else cv2.merge([cv2.LUT(g, lut[:, i].copy()) for i in range(3)])
        wr.write(fr)
        last, n = fr, n + 1
    p.stdout.close(); p.kill(); p.wait()
    if n < frames - 3:
        wr.p.stdin.close(); wr.p.wait()
        raise RuntimeError(f"{path}: film excerpt too short ({n}/{frames} frames) at in={cfg.get('in')}")
    for _ in range(frames - n):
        wr.write(last)
    wr.close()


def _job(a):
    cv2.setNumThreads(1)
    path, out, frames, fps, size, cfg = a
    (film_clip if cfg["kind"] == "film" else still_clip)(path, out, frames, fps, size, cfg)
    return out


def build(jobs, workers=4):
    """jobs: (source path, out path, frames, fps, size, cfg). Existing outputs are skipped (names carry a hash)."""
    todo = [j for j in jobs if not Path(j[1]).exists()]
    for j in todo:
        Path(j[1]).parent.mkdir(parents=True, exist_ok=True)
    print(f"plates: {len(jobs)-len(todo)} cached, {len(todo)} to build", flush=True)
    for j in todo:  # depth inference is multi-threaded already, so do it before the pool
        if j[5]["kind"] == "parallax":
            depth_map(j[0], load_still(j[0], j[5].get("crop"), j[5].get("levels", True)))
    # spawn, not fork: OpenCV/ONNX threads already running in the parent would deadlock forked children.
    with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) as ex:
        for i, o in enumerate(ex.map(_job, todo), 1):
            print(f"  [{i}/{len(todo)}] {Path(o).name}", flush=True)
