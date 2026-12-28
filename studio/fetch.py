"""Download the assets a production's manifest lists but this machine lacks. A file is kept only if it matches its recorded sha256."""
from __future__ import annotations
import re, time
import requests
from .config import Production, file_sha

UA = {"User-Agent": "StudioArchiveClient/0.1 (generic media research script)"}


def film_url(item):
    """The MP4 behind a Library of Congress film page."""
    d = requests.get(item.rstrip("/") + "/", params={"fo": "json"}, headers=UA, timeout=60); d.raise_for_status()
    for r in d.json().get("resources", []):
        for f in r.get("files", []):
            for x in f:
                if x.get("mimetype") == "video/mp4" and x.get("url"): return x["url"]


def build(prod: Production, used_only=True):
    text = "".join((prod.dir / n).read_text() for n in ("storyboard.yaml", "thumbnail.yaml") if (prod.dir / n).exists())
    todo = [a for a in prod.manifest().values() if not (prod.dir / a["path"]).exists() and (not used_only or re.search(rf"asset: {re.escape(a['id'])}\b", text))]
    bad = []
    for i, a in enumerate(todo, 1):
        p = prod.dir / a["path"]; p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_name(p.name + ".part")
        try:
            url = a.get("file_url") or (film_url(a["source_url"]) if a.get("kind") == "film" and "loc.gov/item/" in a["source_url"] else None)
            if not url or p.suffix.lower() != "." + url.rsplit(".", 1)[-1].lower(): bad.append(f"{a['id']}: get it by hand from {a['source_url']}"); continue
            with requests.get(url, headers=UA, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for c in r.iter_content(1 << 20): f.write(c)
            if file_sha(tmp) != a["sha256"]: bad.append(f"{a['id']}: the download differs from the file that was cleared; not kept"); continue
            tmp.replace(p); print(f"  [{i}/{len(todo)}] {a['id']}", flush=True)
        except requests.RequestException as e: bad.append(f"{a['id']}: {type(e).__name__}")
        finally:
            tmp.unlink(missing_ok=True); time.sleep(1)
    print(f"fetch: {len(todo) - len(bad)} downloaded, {len(bad)} to get by hand")
    if bad: raise SystemExit("Still missing:\n  " + "\n  ".join(bad))
