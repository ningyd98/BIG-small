#!/usr/bin/env bash
set -euo pipefail
umask 077
program=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/program
if (( $# != 5 )); then
  echo "usage: $0 PROJECT_ROOT RUNTIME_VIEW ARCHIVE_DIR PREVIOUS_TOOLS_DIR NEW_RESULT_DIR" >&2
  exit 2
fi
project=$(realpath -- "$1")
runtime=$(realpath -- "$2")
archive=$(realpath -- "$3")
previous=$(realpath -- "$4")
result=$(realpath -m -- "$5")
paired="$archive/g3-r593-paired-controls-20261205"
blind="$paired/review-resume/blind"
bounds="$archive/g3-r593-continuous-support-20261205/strict-out/fit/bounds.json"
mkdir "$result"
mkdir "$result"/{blind-a,blind-b,score-a,score-b,tests}
sha256sum "$program"/{marker_plane_blind,score_marker_plane,test_marker_plane}.py "$0" >"$result/program.sha256"
args=(--unshare-net --unshare-user --uid 0 --gid 0 --unshare-pid --new-session --die-with-parent
  --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib
  --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp
  --ro-bind "$project/.venv" "$project/.venv"
  --ro-bind "$runtime/src" "$runtime/src"
  --ro-bind "$previous/support_geometry.py" /tools/support_geometry.py
  --ro-bind "$program/marker_plane_blind.py" /tools/marker_plane_blind.py
  --ro-bind "$bounds" /bounds.json --clearenv --setenv HOME /nonexistent --setenv PATH /usr/bin:/bin
  --setenv PYTHONPATH "$runtime/src:/tools" --setenv OPENBLAS_NUM_THREADS 1
  --setenv OMP_NUM_THREADS 1 --setenv PYTHONDONTWRITEBYTECODE 1 --chdir /tmp)
python="$project/.venv/bin/python"
bwrap "${args[@]}" --ro-bind "$blind" /blind --ro-bind "$program/test_marker_plane.py" /tools/test_marker_plane.py   --bind "$result/tests" /out --setenv R593_MARKER_BLIND_TEST_INPUT /blind   --setenv R593_MARKER_BOUNDS_TEST_INPUT /bounds.json   "$python" -B -m pytest -q -p no:cacheprovider --junitxml=/out/tests.xml /tools/test_marker_plane.py   >"$result/tests/stdout" 2>"$result/tests/stderr"
for slot in blind-a blind-b; do
  bwrap "${args[@]}" --ro-bind "$blind" /blind --bind "$result/$slot" /out     "$python" -B /tools/marker_plane_blind.py --manifest /blind/manifest.json --bounds /bounds.json     --out /out/sealed.json >"$result/$slot/stdout" 2>"$result/$slot/stderr"
done
cmp "$result/blind-a/sealed.json" "$result/blind-b/sealed.json"
for suffix in a b; do
  order=()
  if [[ "$suffix" = b ]]; then order=(--reverse-read-order); fi
  bwrap "${args[@]}" --ro-bind "$paired/originals" /originals --ro-bind "$paired/registry" /registry     --ro-bind "$blind/manifest.json" /manifest.json --ro-bind "$result/blind-$suffix/sealed.json" /sealed.json     --ro-bind "$program/score_marker_plane.py" /tools/score_marker_plane.py     --ro-bind "$paired/program/read_controls.py" /tools/read_controls.py --bind "$result/score-$suffix" /out     "$python" -B /tools/score_marker_plane.py --originals /originals --registry /registry --manifest /manifest.json     --bounds /bounds.json --sealed /sealed.json --out /out/scored.json "${order[@]}"     >"$result/score-$suffix/stdout" 2>"$result/score-$suffix/stderr"
done
cmp "$result/score-a/scored.json" "$result/score-b/scored.json"
sha256sum -c "$result/program.sha256"
sha256sum "$result"/{tests/tests.xml,blind-a/sealed.json,score-a/scored.json}
