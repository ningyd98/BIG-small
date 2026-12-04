#!/usr/bin/env bash
set -euo pipefail
project=$1
candidate=$2
seal=$3
sha=$4
tools=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
namespace=$(readlink /proc/self/ns/net)
bwrap --unshare-net --unshare-user --uid 0 --gid 0 --unshare-pid --new-session --die-with-parent \
  --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib \
  --symlink usr/lib64 /lib64 --dev /dev --proc /proc --dir /tmp --dir /empty \
  --ro-bind "$project/.venv" "$project/.venv" --ro-bind "$candidate/src" /runtime/src \
  --ro-bind "$tools/frame_identity.py" /tool/frame_identity.py \
  --ro-bind "$tools/visible_geometry.py" /tool/visible_geometry.py \
  --ro-bind "$seal" /input/frame.json \
  --chdir /empty --clearenv --setenv PATH /usr/bin:/bin --setenv HOME /nonexistent \
  --setenv PYTHONPATH /runtime/src:/tool --setenv PYTHONDONTWRITEBYTECODE 1 \
  --setenv OPENBLAS_NUM_THREADS 1 --setenv OMP_NUM_THREADS 1 \
  /usr/bin/bash -ec 'test "$(readlink /proc/self/ns/net)" != "$1"; test ! -e "$2/cache"; test ! -e /input/instances.i32; exec "$2/.venv/bin/python" -B /tool/visible_geometry.py /input/frame.json "$3"' sh "$namespace" "$project" "$sha"
