#!/usr/bin/env bash
set -euo pipefail
umask 077
if (( $# != 4 )); then
  echo "usage: $0 PROJECT_ROOT RUNTIME_VIEW CACHE_ROOT NEW_OUTPUT" >&2
  exit 2
fi
project=$(realpath -- "$1")
runtime=$(realpath -- "$2")
cache=$(realpath -- "$3")
output=$(realpath -m -- "$4")
home_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
trial="$cache/plan-wait-sol62-worker-984583"
older="$cache/b0-g1-original-source-recovery-01/single-native-01"
workbench="$cache/g3-workbench-v4-live-sol62-20261205/readback/verified-a.json"
mkdir "$output"
sha256sum "$home_dir/program/audit_b0_v3_originals.py" "$0" >"$output/program.sha256"
args=(--unshare-net --unshare-user --disable-userns --assert-userns-disabled
  --uid 0 --gid 0 --unshare-pid --new-session --die-with-parent --cap-drop ALL
  --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib
  --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$project/.venv" "$project/.venv"
  --ro-bind "$trial" /trial --ro-bind "$home_dir/program/audit_b0_v3_originals.py" /tools/audit_b0_v3_originals.py
  --clearenv --setenv PATH /usr/bin:/bin --setenv HOME /nonexistent
  --setenv PYTHONPATH /code/src:/code:/tools --setenv PYTHONDONTWRITEBYTECODE 1
  --setenv OPENBLAS_NUM_THREADS 1 --setenv OMP_NUM_THREADS 1)
for mode in historical current; do
  code="$runtime"
  if [[ "$mode" == historical ]]; then code="$trial/worker/source"; fi
  mkdir "$output/$mode"
  bwrap "${args[@]}" --ro-bind "$code" /code --bind "$output/$mode" /out --remount-ro / --chdir /code \
    "$project/.venv/bin/python" -B /tools/audit_b0_v3_originals.py entry --trial /trial --out /out/checked.json \
    >"$output/$mode/stdout" 2>"$output/$mode/stderr"
done
for mode in a b; do
  mkdir "$output/matrix-$mode"
  reverse=()
  if [[ "$mode" == b ]]; then reverse=(--reverse); fi
  bwrap "${args[@]}" --ro-bind "$runtime" /code --ro-bind "$older" /older --ro-bind "$workbench" /workbench.json \
    --bind "$output/matrix-$mode" /out --remount-ro / --chdir /code \
    "$project/.venv/bin/python" -B /tools/audit_b0_v3_originals.py matrix --trial /trial --older /older \
    --workbench /workbench.json --sqlite-copy /out/sqlite --out /out/verified.json "${reverse[@]}" \
    >"$output/matrix-$mode/stdout" 2>"$output/matrix-$mode/stderr"
done
cmp "$output/historical/checked.json" "$output/current/checked.json"
cmp "$output/matrix-a/verified.json" "$output/matrix-b/verified.json"
sha256sum -c "$output/program.sha256"
sha256sum "$output"/{historical/checked.json,matrix-a/verified.json}
