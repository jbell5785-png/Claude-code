#!/usr/bin/env python3
"""Re-runs experiments from their configuration files and compares the output, byte for byte, with what is stored.

  python3 validation/check_reproduction.py NAME            complete rerun, compared with the stored fingerprint
  python3 validation/check_reproduction.py NAME GAMES      first GAMES games only, compared with the stored game list (main_* only)
"""
import hashlib, json, lzma, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
name = sys.argv[1]; part = int(sys.argv[2]) if len(sys.argv) > 2 else None
cmd = [ROOT / ("build/carc2" if name.startswith("two_") else "build/carc"), "run", ROOT / f"configs/{name}.cfg"] + ([f"games={part}"] if part else [])
js = ROOT / f"data/summary/{name}.json"; s = json.loads(js.read_text()); raw = ROOT / f"data/raw/{name}.csv.xz"
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); new, old = hashlib.sha256(), hashlib.sha256(); same = True; size = 0
f = lzma.open(raw, "rb") if raw.exists() else None
while b := p.stdout.read(1 << 20):
    new.update(b); size += len(b)
    if f: o = f.read(len(b)); old.update(o); same &= o == b
assert p.wait() == 0
if f and not part: same &= f.read(1) == b""
if not part:
    if "output_sha256" in s: same &= s["output_sha256"] == new.hexdigest()
    elif f and same: s["output_sha256"] = old.hexdigest(); js.write_text(json.dumps(s, indent=1)); print("  fingerprint of the stored game list recorded in", js.name)
    elif not f: sys.exit(f"{name}: nothing to compare with")
print(f"{name}: {'first ' + format(part, ',') if part else 'all ' + format(s['games'], ',')} games re-run, {size:,} bytes, {'IDENTICAL' if same else 'DIFFERENT'}"); sys.exit(not same)
