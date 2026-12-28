"""YouTube upload. OFF by default, and never more public than 'private'.

All of these must hold: the channel has `publishing: {enabled: true}`; the production has approval.yaml, written by a
person, naming the exact video file hash; QA has no FAIL; and YOUTUBE_ACCESS_TOKEN is set. Going public is always done
by a person in YouTube Studio. NOT YET TESTED against the live API (no credentials were available)."""
from __future__ import annotations
import os
from .config import Production, file_sha, read_json, read_yaml


def blockers(prod: Production, video):
    b = []
    if not (prod.channel.get("publishing") or {}).get("enabled"):
        b.append("publishing is disabled in channel.yaml")
    ap = prod.dir / "approval.yaml"
    a = read_yaml(ap) if ap.exists() else None
    sha = file_sha(video) if video.exists() else None
    if not sha: b.append("no finished video")
    if not a or not a.get("approved_by"): b.append("no approval.yaml from a human reviewer")
    elif a.get("video_sha256") != sha: b.append("approval.yaml is for a different version of the video")
    q = read_json(prod.out / "qa_report.json")
    if not q or q["sha256"] != sha: b.append("no QA report for this exact file")
    elif q["verdict"] == "FAIL": b.append("QA verdict is FAIL")
    if not os.environ.get("YOUTUBE_ACCESS_TOKEN"): b.append("YOUTUBE_ACCESS_TOKEN is not set")
    return b


def upload(prod: Production):
    import requests
    video = prod.out / f"{prod.slug}.mp4"
    if b := blockers(prod, video):
        raise SystemExit("Not uploading:\n  - " + "\n  - ".join(b))
    meta = read_json(prod.out / "youtube_metadata.json")
    assert meta["status"]["privacyStatus"] == "private"
    H = {"Authorization": f"Bearer {os.environ['YOUTUBE_ACCESS_TOKEN']}"}
    body = {k: meta[k] for k in ("snippet", "status", "paidProductPlacementDetails")}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails",
                      headers={**H, "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)}, json=body, timeout=60)
    r.raise_for_status()
    with open(video, "rb") as f:
        r = requests.put(r.headers["Location"], headers={**H, "Content-Type": "video/mp4"}, data=f, timeout=3600)
    r.raise_for_status()
    print("uploaded as PRIVATE:", r.json()["id"])
