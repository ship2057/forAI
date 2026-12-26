#!/bin/sh
# usage: sh r3/run_audit.sh NAME   (never overwrites)
cd "$(dirname "$0")/.." || exit 2
n=${1:?give a new run name}; R=r3/$n; L=r3/logs/$n
[ ! -e "$R" ] || { echo "$R exists"; exit 2; }
mkdir -p "$R" "$L"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
git rev-parse HEAD > "$L/commit.txt"
rc=0
step() { name=$1; shift; "$@" > "$L/$name.log" 2>&1; c=$?; echo "$name=$c" >> "$L/exit_codes.txt"; [ $c -eq 0 ] || rc=1; }
for s in tests r1/tests r2/tests r3/tests; do step "pytest_$(echo $s | tr / _)" python3 -m pytest -v "$s" -p no:cacheprovider; done
step compare python3 r3/src/compare.py "$R/label_consistency.json"
step mutation python3 r3/src/mutation.py "$R"
step preexisting_unchanged sha256sum -c --quiet r3/configs/preexisting_sha256.txt
cat "$L/exit_codes.txt"; exit $rc
