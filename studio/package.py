"""YouTube package: thumbnail, description with chapters, credits and sources, tags, upload metadata."""
from __future__ import annotations
from .config import REMOTION, Production, read_json, read_yaml, run, write_json


def stamp(t):
    t = int(t)
    return f"{t//3600}:{t//60%60:02}:{t%60:02}" if t >= 3600 else f"{t//60}:{t%60:02}"


def used_assets(prod, tl):
    man, seen = prod.manifest(), []
    for sc in tl["scenes"]:
        for s in sc["shots"]:
            for y in [s] + [p for p in s.get("panels", []) if isinstance(p, dict)]:
                if y.get("asset") and y["asset"] not in seen:
                    seen.append(y["asset"])
    return [man[a] for a in seen]


def thumbnail(prod):
    import cv2
    from .plates import load_still
    man = prod.manifest()
    for i, t in enumerate(read_yaml(prod.dir / "thumbnail.yaml")["variants"], 1):
        t = dict(t)
        if t.get("asset"):
            a = man[t.pop("asset")]
            img = load_still(prod.dir / a["path"], t.pop("crop", a.get("crop")))
            k = 1920 / img.shape[1]
            p = REMOTION / "public" / prod.slug / "stills" / f"thumb{i}.jpg"; p.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(p), cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 94])
            t["image"] = f"{prod.slug}/stills/thumb{i}.jpg"
        t["theme"] = prod.channel.get("theme", {})
        pj = prod.build / f"thumb{i}.json"; write_json(pj, t)
        png = prod.out / f"thumbnail_{t.get('name', i)}.png"
        run(["node", REMOTION / "render.mjs", "thumb", pj, png], cwd=REMOTION)
        jpg = png.with_suffix(".jpg")
        run(["ffmpeg", "-y", "-v", "error", "-i", png, "-q:v", "2", jpg]); png.unlink()
        assert jpg.stat().st_size < 2_000_000, "YouTube limit for thumbnails is 2 MB"
        print("thumbnail:", jpg)


def fingerprint(prod, tl):
    """What the upload text depends on. QA compares it, so a package built before a late correction cannot slip through."""
    import hashlib, json
    parts = [(prod.dir / "metadata.yaml").read_text(encoding="utf-8"), [(round(sc["start"], 2), sc.get("chapter")) for sc in tl["scenes"]],
             [(a["id"], a.get("credit"), a.get("licence")) for a in used_assets(prod, tl)]]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:16]


def dossier(prod, tl):
    """script.md (what is said, when, over which pictures) and evidence.md (what each claim rests on), for a human reader."""
    fc = {c["id"]: c for c in (read_yaml(prod.dir / "research" / "factcheck.yaml") or {}).get("claims", [])} if (prod.dir / "research" / "factcheck.yaml").exists() else {}
    segs = {s["id"]: s for s in read_yaml(prod.dir / "script.yaml")["segments"]}
    md = [f"# {read_yaml(prod.dir / 'script.yaml').get('title') or prod.slug}", "", "Full narration with timings. Codes in brackets refer to `evidence.md`.", ""]
    for sc in tl["scenes"]:
        if sc.get("chapter"): md += [f"## {stamp(sc['start'])} {sc['chapter']}", ""]
        for i in sc["segs"]:
            i = i["id"] if isinstance(i, dict) else i
            md += [segs[i]["text"].strip() + (f" [{', '.join(segs[i]['claims'])}]" if segs[i].get("claims") else ""), ""]
        pics = [s["asset"] for s in sc["shots"] if s.get("asset")]
        if pics: md += [f"*Pictures: {', '.join(dict.fromkeys(pics))}*", ""]
    (prod.out / "script.md").write_text("\n".join(md), encoding="utf-8")
    if not fc: return
    used = [c for s in segs.values() for c in s.get("claims", [])]
    ev = ["# Evidence", "", f"{len(set(used))} claims are cited by the script. Verdicts are those recorded by separate fact-checking agents in `research/factcheck.yaml`. Unless someone has signed them off, no person has confirmed them.", ""]
    for i in sorted(set(used), key=lambda x: (x[0], int("".join(ch for ch in x if ch.isdigit()) or 0))):
        c = fc.get(i, {})
        said = [f"- ({k}) {v['text'].strip()}" for k, v in segs.items() if i in (v.get("claims") or [])]
        ev += [f"## {i}: {c.get('status', 'no record').replace('_', ' ')}", "", "In the film now:", *said, "", f"Checked as (may quote earlier wording): {str(c.get('claim', '')).strip()}", ""]
        if c.get("note"): ev += [f"Note: {str(c['note']).strip()}", ""]
        for q in c.get("sources") or []:
            if isinstance(q, dict): ev += [f"- {q.get('title', '')}. {q.get('url', '')}" + (f"\n  > {' '.join(str(q['quote']).split())}" if q.get("quote") else "")]
            else: ev += [f"- {q}"]
        ev += [""]
    (prod.out / "evidence.md").write_text("\n".join(ev), encoding="utf-8")


def build(prod: Production, tl):
    meta = read_yaml(prod.dir / "metadata.yaml")
    ch = [(sc["start"], sc["chapter"]) for sc in tl["scenes"] if sc.get("chapter")]
    if ch and ch[0][0] != 0:
        ch[0] = (0, ch[0][1])
    errors = []
    if tl["duration"] < 90:
        ch = []  # Shorts and tests: YouTube ignores chapters here
    elif len(ch) < 3 or any(b[0] - a[0] < 10 for a, b in zip(ch, ch[1:])):
        errors.append("YouTube chapters need at least 3 entries of 10 s or more")
    credits = {}
    for a in used_assets(prod, tl):
        credits.setdefault(a["credit"], []).append(a)
    by = sorted({f"{a.get('title') or a['id']} ({a['licence'].upper()}, {a['source_url']})" for a in used_assets(prod, tl) if a["licence"] in ("cc-by", "cc-by-sa", "odbl")})
    rights = f"Used under licence: {'; '.join(by)}." if by else "All are public domain or carry no known restrictions."
    lines = [meta["description"].strip(), "", "CHAPTERS"] + [f"{stamp(t)} {n}" for t, n in ch]
    lines += ["", "SOURCES"] + [f"- {s}" for s in meta["sources"]]
    lines += ["", "PICTURES", f"Archive film and photographs: {'; '.join(credits)}. {rights}",
              "", "HOW THIS WAS MADE", meta["disclosure"].strip()]
    desc = "\n".join(lines)
    if len(desc) > 5000: errors.append(f"description is {len(desc)} characters (limit 5000)")
    if "<" in desc or ">" in desc: errors.append("description contains angle brackets, which YouTube rejects")
    if len(meta["title"]) > 100: errors.append("title over 100 characters")
    tags = meta["tags"]
    if sum(len(t) + 2 * (" " in t) + 1 for t in tags) > 500: errors.append("tags over 500 characters")
    if errors:
        raise SystemExit("Packaging errors:\n  " + "\n  ".join(errors))
    (prod.out / "description.txt").write_text(desc, encoding="utf-8")
    write_json(prod.out / "youtube_metadata.json", {
        "snippet": {"title": meta["title"], "description": desc, "tags": tags, "categoryId": str(meta.get("category", 27)), "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": bool(meta.get("contains_synthetic_media", True)), "embeddable": True, "license": "youtube"},
        "paidProductPlacementDetails": {"hasPaidProductPlacement": bool(meta.get("paid_placement", False))},
        "alternate_titles": meta.get("alternate_titles", []), "built_from": fingerprint(prod, tl)})
    md = ["# Asset record", "", "| Asset | Title | Date | Source | Licence | Rights note |", "|---|---|---|---|---|---|"]
    md += [f"| {a['id']} | {a.get('title','')} | {a.get('date','')} | {a['source_url']} | {a['licence']} | {str(a.get('rights_note','')).replace('|','/').replace(chr(10),' ')} |" for a in used_assets(prod, tl)]
    (prod.out / "asset_record.md").write_text("\n".join(md), encoding="utf-8")
    dossier(prod, tl)
    print(f"package: description {len(desc)} chars, {len(ch)} chapters, {len(tags)} tags")
