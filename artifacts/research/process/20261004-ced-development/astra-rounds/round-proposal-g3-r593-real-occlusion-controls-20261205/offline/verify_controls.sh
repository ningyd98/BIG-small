#!/usr/bin/env bash
set -euo pipefail
area=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
support=$1
project='/home/ningyd/文档/ChatGPT/BIGsmall'
runtime=/tmp/bigsmall-g3-v4-live.aWDESp/runtime
umask 077
bound="$support/strict-out/fit/bounds.json"
test "$(sha256sum "$bound" | cut -d' ' -f1)" = e05d3452694310e1c368a0879e3ff677fecb4bda213243ae6e5d9f55f26a124f
review="$area/review"
mkdir "$review"
(
  cd "$area"
  find originals registry -type f -print0 | sort -z | xargs -0 -r sha256sum
) >"$review/originals.sha256"
args=(--unshare-net --unshare-user --uid 0 --gid 0 --unshare-pid --new-session --die-with-parent
  --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib
  --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp
  --ro-bind "$project/.venv" "$project/.venv"
  --ro-bind "$runtime/src" "$runtime/src"
  --ro-bind "$support/program/support_geometry.py" /tools/support_geometry.py
  --clearenv --setenv HOME /nonexistent --setenv PATH /usr/bin:/bin
  --setenv PYTHONPATH "$runtime/src:/tools" --setenv OPENBLAS_NUM_THREADS 1
  --setenv OMP_NUM_THREADS 1 --setenv PYTHONDONTWRITEBYTECODE 1 --chdir /tmp)
score_inputs=(--ro-bind "$area/program/read_controls.py" /tools/read_controls.py
  --ro-bind "$area/originals" /originals --ro-bind "$area/registry" /registry)
bwrap "${args[@]}" "${score_inputs[@]}" --bind "$review" /review \
  "$project/.venv/bin/python" -B /tools/read_controls.py --originals /originals --registry /registry \
  --blind /review/blind
for run in a b; do
  blind="$review/blind-$run"
  score="$review/score-$run"
  mkdir "$blind" "$score"
  bwrap "${args[@]}" --ro-bind "$support/program/blind_support_test.py" /tools/blind_support_test.py \
    --ro-bind "$review/blind" /blind --ro-bind "$bound" /bounds.json --bind "$blind" /review \
    "$project/.venv/bin/python" -B /tools/blind_support_test.py \
    --manifest /blind/manifest.json --bounds /bounds.json --out /review/sealed.json \
    >"$blind/stdout" 2>"$blind/stderr"
  bwrap "${args[@]}" "${score_inputs[@]}" --ro-bind "$runtime/configs" "$runtime/configs" \
    --ro-bind "$runtime/assets" "$runtime/assets" --ro-bind "$review/blind" /blind \
    --ro-bind "$blind/sealed.json" /sealed.json --bind "$score" /review \
    "$project/.venv/bin/python" -B /tools/read_controls.py --originals /originals --registry /registry \
    --blind /blind --sealed /sealed.json --score /review/scored.json \
    >"$score/stdout" 2>"$score/stderr"
done
cmp "$review/blind-a/sealed.json" "$review/blind-b/sealed.json"
cmp "$review/score-a/scored.json" "$review/score-b/scored.json"
(
  cd "$area"
  sha256sum --quiet -c "$review/originals.sha256"
)
sha256sum "$review/blind-a/sealed.json" "$review/score-a/scored.json"
