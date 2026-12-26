#!/bin/sh
# Re-run the M1-R2 audit from the PUBLIC archive plus the overlay. Writes only to OUTDIR.
# usage: sh m1_r2_audit/reproduce.sh OUTDIR
here=$(cd "$(dirname "$0")" && pwd); repo=$(dirname "$here")
out=${1:?give a new output directory}
[ ! -e "$out" ] || { echo "$out exists, refusing to overwrite"; exit 2; }
echo "a62aafdb9421bf4936f19564c4fd7974fad997170909e3b9626d1e45bb9e16db  $repo/Hydrogen_M1_R2.tar.xz" | sha256sum -c --quiet || exit 2
w=$(mktemp -d); tar -xJf "$repo/Hydrogen_M1_R2.tar.xz" -C "$w" || exit 2
mkdir -p "$w/m1/r3"
for p in src tests configs run_audit.sh; do cp -R "$here/overlay/r3/$p" "$w/m1/r3/"; done
GIT_CEILING_DIRECTORIES="$w" sh "$w/m1/r3/run_audit.sh" public; rc=$?
mkdir -p "$out"; cp -R "$w/m1/r3/public" "$out/results"; cp -R "$w/m1/r3/logs/public" "$out/logs"
rm -f "$out/logs/commit.txt"      # the extracted tree is not a git checkout
rm -rf "$w"; exit $rc
