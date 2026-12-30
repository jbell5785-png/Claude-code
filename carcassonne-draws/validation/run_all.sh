#!/bin/sh
# Complete validation suite. Run from anywhere; takes roughly 15 minutes on 4 cores. Output is stored next to this file.
set -e
cd "$(dirname "$0")/.."; V=validation; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
step() { echo; echo "== $*"; }
{
date -u "+Run on %Y-%m-%d %H:%M UTC"; make -s all build/carc_san; sha256sum build/carc build/carc2
step "Rules tests"; build/test_rules | tee $V/rules_tests.txt | tail -1
step "Statistics, seeding and reproducibility tests"; python3 -m pytest -q tests 2>&1 | tail -1
step "Memory and undefined-behaviour checks (sanitizer build)"
build/carc_san run configs/main_random.cfg games=1200 > "$T/a" 2>"$T/e1"; build/carc run configs/main_random.cfg games=1200 > "$T/b" 2>/dev/null; cmp "$T/a" "$T/b"
build/carc_san run configs/main_competent.cfg games=120 > "$T/a" 2>"$T/e2"; build/carc_san run configs/main_competitive.cfg games=6 > "$T/a" 2>"$T/e3"
if grep -h "runtime error\|Sanitizer" "$T"/e?; then exit 1; fi; echo "no errors reported"
step "Independent rules engine, replaying new games move by move"
build/carc trace configs/main_random.cfg games=1002 seed=777001 > "$T/random.jsonl" 2>/dev/null
build/carc trace configs/main_competent.cfg games=1002 seed=777002 > "$T/competent.jsonl" 2>/dev/null
build/carc trace configs/main_competitive.cfg games=300 seed=777003 > "$T/competitive.jsonl" 2>/dev/null
python3 $V/reference_engine.py --selftest | tail -3
python3 $V/reference_engine.py --jobs 2 "$T"/*.jsonl > $V/reference_engine_result.txt; grep -iE "games|checks|mismatch" $V/reference_engine_result.txt | head -8
step "Can the checks detect errors? (corrupted games and wrong rules)"
python3 $V/mutation_check.py "$T/random.jsonl" "$T/competent.jsonl" | tee $V/mutation_check_result.txt
step "Main totals recounted from the raw game lists without the project's statistics code"; python3 $V/recompute_totals.py
step "Reproducibility of the stored results"
python3 $V/check_reproduction.py main_random; python3 $V/check_reproduction.py main_competent; python3 $V/check_reproduction.py main_competitive 12000
for n in sens_random_joint sens_noise_8 sens_farm_never; do python3 $V/check_reproduction.py $n; done
echo; echo "ALL STEPS COMPLETED"
} 2>&1 | tee $V/validation_summary.txt
tail -1 $V/validation_summary.txt | grep -q "ALL STEPS COMPLETED"
