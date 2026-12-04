#!/usr/bin/env bash
set -euo pipefail
umask 077
project=/home/ningyd/文档/ChatGPT/BIGsmall
area=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
output="$area/role-evidence"
cwd="$area/role-runtime"
old=/tmp/bigsmall-g3-v4-live.aWDESp
reference=/tmp/bigsmall-g3-blind-frame.9kP0JY/live
stage=${1-}
mode=${2-}
host_namespace=$(readlink /proc/self/ns/net)
network=(--unshare-net)
payment=false
case "$stage" in
    paid) network=(); payment=true; [[ $# == 1 ]] ;;
    budget)
        [[ $# == 2 ]]
        case "$mode" in serial|concurrency|mismatched_model|duplicate_claim|window|late_lower_boundary|redirect|bypass) ;;
            *) exit 3 ;; esac ;;
    preview|cold) [[ $# == 2 && ( "$mode" == a || "$mode" == b ) ]] ;;
    audit|asset|vault|egress-read) [[ $# == 1 ]] ;;
    *) exit 3 ;;
esac
exec 9>"$area/stage.lock"
flock -n 9
credential=()
if [[ "$stage" == vault || "$payment" == true ]]; then
    db="$project/data/model_control.db"
    namespace_id=$(printf '%s' "$db" | sha256sum | awk '{print $1}')
    vault="/home/ningyd/.local/share/BIGsmall/model-control-secrets/$namespace_id"
    test -f "$vault/vault.lock"
    credential=(--ro-bind "$db" "$db" --ro-bind-try "$db-wal" "$db-wal" --ro-bind-try "$db-shm" "$db-shm" --ro-bind "$vault" "$vault" --bind "$vault/vault.lock" "$vault/vault.lock")
fi
invoke=("$area/launchers/verify_sol_role.py" "$stage" "$output" "$host_namespace")
if [[ -n "$mode" ]]; then invoke+=(--mode "$mode"); fi
mkdir -p "$output"/{tmp,settings,xdg}
label="$stage${mode:+-$mode}"
set -o noclobber
timeout --signal=TERM --kill-after=10s 240s bwrap "${network[@]}" --unshare-user --uid 0 --gid 0 --unshare-pid --new-session --die-with-parent \
    --ro-bind /usr /usr --ro-bind /etc /etc --ro-bind /sys /sys \
    --ro-bind-try /run/systemd/resolve /run/systemd/resolve \
    --symlink usr/bin /bin --symlink usr/sbin /sbin --symlink usr/lib /lib \
    --symlink usr/lib64 /lib64 --dev /dev --proc /proc --dir /tmp \
    --ro-bind "$project/.venv" "$project/.venv" \
    --ro-bind "$project/.git" "$project/.git" \
    --ro-bind "$project/artifacts/research/process/20261004-ced-development/astra-rounds" "$project/artifacts/research/process/20261004-ced-development/astra-rounds" \
    --ro-bind "$project/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/renderer.lock" "$project/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/renderer.lock" \
    --ro-bind "$project/cache" "$project/cache" \
    --ro-bind "$old/runtime" "$old/runtime" --ro-bind "$old/live/launchers" "$old/live/launchers" \
    --ro-bind "$old/live/run_stage.sh" "$old/live/run_stage.sh" \
    --ro-bind "$old/live/role-runtime/configs/research/ced_roles.yaml" "$old/live/role-runtime/configs/research/ced_roles.yaml" \
    --ro-bind "$reference/role-evidence/nominal" "$reference/role-evidence/nominal" \
    --ro-bind "$reference/role-runtime/configs/research/ced_roles.yaml" "$reference/role-runtime/configs/research/ced_roles.yaml" \
    --ro-bind "$area" "$area" --bind "$output" "$output" "${credential[@]}" --chdir "$cwd" --clearenv \
    --setenv PATH /usr/bin:/bin --setenv HOME /home/ningyd --setenv TMPDIR "$output/tmp" \
    --setenv LC_ALL C.UTF-8 --setenv XDG_CONFIG_HOME "$output/settings" --setenv XDG_RUNTIME_DIR "$output/xdg" \
    --setenv GIT_OPTIONAL_LOCKS 0 --setenv MUJOCO_GL egl --setenv LIBGL_ALWAYS_SOFTWARE 1 \
    --setenv PYTHONDONTWRITEBYTECODE 1 --setenv OPENBLAS_NUM_THREADS 1 --setenv OMP_NUM_THREADS 1 \
    --setenv BIGSMALL_VLM_ALLOW_PAID_CALL "$payment" \
    "$project/.venv/bin/python" -B "${invoke[@]}" >"$output/$label.stdout" 2>"$output/$label.stderr"
