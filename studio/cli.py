"""studio <command> <production>. Every step is safe to repeat; finished work is cached."""
from __future__ import annotations
import argparse, sys, time
from .config import REMOTION, ROOT, Production, file_sha, read_json, run, write_json

STEPS = ["voice", "timeline", "plates", "render", "mix", "assemble", "package", "qa"]


def log(prod, step, status, secs, note=""):
    p = prod.build / "run_log.json"; d = read_json(p, []); d.append({"step": step, "status": status, "seconds": round(secs, 1), "at": time.strftime("%F %T"), "note": note[:400]}); write_json(p, d)


def do(step, prod, a):
    from . import align, assemble, mix, package, plates, qa, timeline, tts
    only = a.only.split(",") if a.only else None
    if step == "voice":
        tts.synth(prod, only, a.allow_spend, a.force); align.align(prod)
    elif step == "timeline":
        timeline.build(prod)
    elif step == "plates":
        tl, jobs = timeline.build(prod); timeline.export_stills(prod, tl); plates.build(jobs)
    elif step in ("render", "stills"):
        import subprocess
        args = ["node", str(REMOTION / "render.mjs"), "stills" if step == "stills" else "scenes", str(prod.build / "timeline.json"),
                str(prod.build / ("stills" if step == "stills" else "scenes_draft" if a.draft else "scenes"))] + ([a.only] if a.only else []) + (["--draft"] if a.draft else [])
        if subprocess.run(args, cwd=REMOTION).returncode: raise RuntimeError("render failed")
    elif step == "mix":
        mix.build(prod, read_json(prod.build / "timeline.json"))
    elif step == "assemble":
        assemble.build(prod, read_json(prod.build / "timeline.json"), a.draft)
    elif step == "package":
        package.build(prod, read_json(prod.build / "timeline.json")); package.thumbnail(prod)
    elif step == "qa":
        r = qa.check(prod, prod.out / (f"{prod.slug}.draft.mp4" if a.draft else f"{prod.slug}.mp4"), read_json(prod.build / "timeline.json"), a.fast, a.draft)
        if r["verdict"] == "FAIL": raise RuntimeError("QA failed; see output/qa_report.md")


def status(slug=None):
    for d in sorted((ROOT / "productions").glob("*/production.yaml")):
        if slug and d.parent.name != slug: continue
        p = Production.load(d.parent.name); tl = read_json(p.build / "timeline.json"); q = read_json(p.out / "qa_report.json"); film = p.out / f"{p.slug}.mp4"
        stale = q and (not film.exists() or q["sha256"] != file_sha(film))
        idx = read_json(p.build / "scenes" / "index.json", {})
        n = sum((p.build / "scenes" / f).exists() for f in idx.values())
        print(f"{p.slug}\n  channel {p.meta['channel']} | {p.meta.get('status','?')} | timeline {tl['duration']/60:.1f} min, {n}/{len(tl['scenes'])} scenes rendered" if tl else f"{p.slug}\n  no timeline yet")
        print(f"  video {'yes' if (p.out / (p.slug + '.mp4')).exists() else 'no'} | QA {q['verdict'] + ' ' + str(q['summary']) + (' (for an EARLIER file, not this one)' if stale else '') if q else 'not run'}")


def main():
    ap = argparse.ArgumentParser(prog="studio", description=__doc__)
    ap.add_argument("command", choices=STEPS + ["all", "stills", "shorts", "share", "fetch", "status", "retention", "publish"])
    ap.add_argument("production", nargs="?"); ap.add_argument("file", nargs="?")
    ap.add_argument("--only", help="comma-separated segment or scene ids"); ap.add_argument("--from", dest="start", choices=STEPS)
    ap.add_argument("--draft", action="store_true", help="half-size, fast"); ap.add_argument("--fast", action="store_true", help="skip slow QA")
    ap.add_argument("--mb", type=int, default=95, help="share: size of the small copy")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--allow-spend", action="store_true", help="permit paid providers")
    a = ap.parse_args()
    if a.command == "status": return status(a.production)
    if not a.production: ap.error("name a production")
    prod = Production.load(a.production)
    if a.command == "retention":
        from .analytics import retention
        return retention(prod, a.file)
    if a.command == "shorts":
        from .shorts import build
        return build(prod)
    if a.command == "share":
        from .assemble import share
        return share(prod, a.mb)
    if a.command == "fetch":
        from .fetch import build
        return build(prod)
    if a.command == "publish":
        from .publish import upload
        return upload(prod)
    steps = STEPS[STEPS.index(a.start) if a.start else 0:] if a.command == "all" else [a.command]
    if a.command == "all": steps = [s for s in steps if s != "timeline"]
    for s in steps:
        t = time.time(); print(f"== {s}", flush=True)
        try:
            do(s, prod, a); log(prod, s, "ok", time.time() - t)
        except (SystemExit, Exception) as e:
            log(prod, s, "failed", time.time() - t, str(e)); print(f"FAILED at {s}: {e}\nFix, then resume with: ./studio.sh all {prod.slug} --from {s}", file=sys.stderr); sys.exit(1)


if __name__ == "__main__":
    main()
