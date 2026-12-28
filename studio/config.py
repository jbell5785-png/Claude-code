"""Paths, YAML/JSON helpers, and production/channel loading. No other module hard-codes paths."""
from __future__ import annotations
import hashlib, json, os, subprocess
from dataclasses import dataclass, field
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
CACHE = ROOT / "cache"
REMOTION = ROOT / "remotion"
PUBLIC = REMOTION / "public"


def read_yaml(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def write_yaml(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, width=110)


def read_json(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p, data):
    """Atomic write, so an interrupted run never leaves half a file."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def digest(*parts) -> str:
    h = hashlib.sha256()
    for x in parts:
        h.update(x if isinstance(x, bytes) else json.dumps(x, sort_keys=True, default=str).encode())
        h.update(b"\0")
    return h.hexdigest()[:16]


def file_sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def run(cmd, **kw):
    """Run a command; on failure raise with the tail of stderr so the cause is visible."""
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} failed ({r.returncode}): {r.stderr[-1500:]}")
    return r


def probe(p) -> dict:
    return json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", p]).stdout)


def duration(p) -> float:
    return float(probe(p)["format"]["duration"])


@dataclass
class Production:
    slug: str
    dir: Path
    meta: dict
    channel: dict = field(default_factory=dict)

    @classmethod
    def load(cls, slug: str) -> "Production":
        d = ROOT / "productions" / slug
        if not (d / "production.yaml").exists():
            raise SystemExit(f"No production '{slug}' ({d}/production.yaml is missing)")
        meta = read_yaml(d / "production.yaml")
        ch = read_yaml(ROOT / "channels" / meta["channel"] / "channel.yaml")
        return cls(slug, d, meta, ch)

    @property
    def fps(self):
        return int(self.meta.get("fps", self.channel.get("fps", 24)))

    @property
    def size(self):
        return tuple(self.meta.get("size", self.channel.get("size", [1920, 1080])))

    @property
    def build(self):
        return self.dir / "build"

    @property
    def out(self):
        return self.dir / "output"

    def segments(self) -> list[dict]:
        return read_yaml(self.dir / "script.yaml")["segments"]

    def storyboard(self) -> dict:
        return read_yaml(self.dir / "storyboard.yaml")

    def manifest(self) -> dict:
        m = read_yaml(self.dir / "assets" / "manifest.yaml") if (self.dir / "assets" / "manifest.yaml").exists() else None
        return {a["id"]: a for a in (m or {}).get("assets", [])}

    def voice(self) -> dict:
        return {**self.channel.get("voice", {}), **self.meta.get("voice", {})}
