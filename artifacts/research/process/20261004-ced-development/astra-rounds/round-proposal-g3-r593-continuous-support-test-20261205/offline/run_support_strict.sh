#!/usr/bin/env bash
set -euo pipefail
area=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project='/home/ningyd/文档/ChatGPT/BIGsmall'
runtime=/tmp/bigsmall-g3-v4-live.aWDESp/runtime
cache="$project/cache/research/proposal-all-tests-sol62-20261130"
umask 077
args=(--unshare-net --unshare-user --uid 0 --gid 0 --unshare-pid --new-session --die-with-parent
  --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib
  --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp
  --ro-bind "$project/.venv" "$project/.venv"
  --ro-bind "$runtime/src" "$runtime/src" --ro-bind "$area/program/support_geometry.py" /tools/support_geometry.py
  --clearenv --setenv HOME /nonexistent --setenv PATH /usr/bin:/bin
  --setenv PYTHONPATH "$runtime/src:/tools" --setenv OPENBLAS_NUM_THREADS 1
  --setenv OMP_NUM_THREADS 1 --setenv PYTHONDONTWRITEBYTECODE 1 --chdir /tmp)
results="$area/strict-out"
mkdir "$results"
fit="$results/fit"
mkdir "$fit"
bwrap "${args[@]}" --ro-bind "$area/program/fit_support_bounds.py" /tools/fit_support_bounds.py --ro-bind "$area/fit-in" /fit-input --bind "$fit" /output \
  --ro-bind "$cache/g3-marked-family-passive-collection-01" "$cache/g3-marked-family-passive-collection-01" \
  --ro-bind "$cache/g3-marked-family-target-motion-02" "$cache/g3-marked-family-target-motion-02" \
  "$project/.venv/bin/python" -B /tools/fit_support_bounds.py \
  --manifest /fit-input/manifest.json --out /output/bounds.json >"$fit/stdout" 2>"$fit/stderr"
for run in a b; do
  slot="$results/blind-$run"
  mkdir "$slot"
  bwrap "${args[@]}" --ro-bind "$area/program/blind_support_test.py" /tools/blind_support_test.py --ro-bind "$area/blind-in" /blind --ro-bind "$fit/bounds.json" /bounds.json \
    --bind "$slot" /output "$project/.venv/bin/python" -B /tools/blind_support_test.py \
    --manifest /blind/manifest.json --bounds /bounds.json --out /output/sealed.json \
    >"$slot/stdout" 2>"$slot/stderr"
done
cmp "$results/blind-a/sealed.json" "$results/blind-b/sealed.json"
score="$results/scoring"
mkdir "$score"
bwrap "${args[@]}" --ro-bind "$area/program/score_support.py" /tools/score_support.py --ro-bind "$area/score-in" /labels \
  --ro-bind "$results/blind-a/sealed.json" /sealed.json --bind "$score" /output \
  "$project/.venv/bin/python" -B /tools/score_support.py --sealed /sealed.json \
  --labels /labels/labels.json --out /output/report.json >"$score/stdout" 2>"$score/stderr"
bwrap "${args[@]}" --ro-bind "$area/program/score_support.py" /tools/score_support.py --ro-bind "$area/score-in" /labels \
  --ro-bind "$results/blind-b/sealed.json" /sealed.json --bind "$score" /output \
  "$project/.venv/bin/python" -B /tools/score_support.py --sealed /sealed.json \
  --labels /labels/shuffled-labels.json --out /output/report-shuffled.json \
  >"$score/shuffled.stdout" 2>"$score/shuffled.stderr"
cmp "$score/report.json" "$score/report-shuffled.json"
sha256sum "$fit/bounds.json" "$results/blind-a/sealed.json" "$score/report.json"
