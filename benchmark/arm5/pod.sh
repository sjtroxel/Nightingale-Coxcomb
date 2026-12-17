#!/usr/bin/env bash
# The rented machine's steps (Phase 4 Part 1 IMPLEMENTATION doc §9.3, §12, §13), one at a time, as export.sh is.
# Copy the repo's benchmark/ folder to the pod and run this from it. Work files go under $NC_WORK (default ~/nc).
#
#   deadman <minutes>   FIRST, on every pod: a background timer that deletes this pod after <minutes>
#   deadman-status      is a timer running, when does it fire, the log's last lines
#   ollama              install the addendum's Ollama version and serve on the pod's loopback, one at a time
#   ollama-restart <P>  serve again with OLLAMA_NUM_PARALLEL=<P>, then load the teacher (warm)
#   warm                load the teacher at the addendum's num_ctx, so no timed run waits for the load
#   ollama-stop         stop it (frees the GPU)
#   teacher             download the addendum's teacher file, check it, `ollama create` it, load it (warm)
#   train-env           a venv with Unsloth; its versions frozen to pip-freeze-train.txt
#   export-tools        export.sh's own tools (llama.cpp at its pinned tag, the converter's venv)
#   weights             the publisher's 4B at the pinned revision (export.sh weights)
#   gpu-watch           record the GPU's memory every 5 s to gpu-memory.csv
#   done <minutes>      a job is finished: re-arm the timer for the transfer window
#
# No step deletes the pod except the timer: the files are still on it until he has them.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
SELF=$HERE/$(basename "$0")
ADDENDUM=${NC_ADDENDUM:-$HERE/addendum-1.toml}
EXPORT_SH=$HERE/../export/export.sh
WORK=${NC_WORK:-$HOME/nc}
TIMER_PID=$WORK/deadman.pid
TIMER_LOG=$WORK/deadman.log
OLLAMA_PID=$WORK/ollama.pid
WATCH_PID=$WORK/gpu-watch.pid
API=http://127.0.0.1:11434

usage() { sed -n '2,18p' "$SELF"; }
die() { echo "pod.sh: $*" >&2; exit 1; }
whole() { [[ "$1" =~ ^[1-9][0-9]*$ ]] || die "needs a whole number of at least 1, not '$1'"; }

# A value from the addendum, by its dotted key.
value() {
  python3 -c '
import sys, tomllib
table = tomllib.load(open(sys.argv[1], "rb"))
for key in sys.argv[2].split("."):
    table = table[key]
print(table)' "$ADDENDUM" "$1"
}

# RunPod sets these on the pod's first process; an SSH session may not have inherited them.
pod_variable() { tr '\0' '\n' < "${NC_PROC_ENVIRON:-/proc/1/environ}" 2>/dev/null | sed -n "s/^$1=//p" | head -n 1; }

pod_identity() {
  [ -n "${RUNPOD_POD_ID:-}" ] || RUNPOD_POD_ID=$(pod_variable RUNPOD_POD_ID)
  [ -n "${RUNPOD_API_KEY:-}" ] || RUNPOD_API_KEY=$(pod_variable RUNPOD_API_KEY)
  [ -n "$RUNPOD_POD_ID" ] || die "RUNPOD_POD_ID is not set: the timer is NOT armed"
  [ -n "$RUNPOD_API_KEY" ] || die "the pod's API key is not set: the timer is NOT armed"
  export RUNPOD_POD_ID RUNPOD_API_KEY
}

# Kill a background job this script started (its own process group), only if the PID is still that job.
stop_job() {
  local file=$1 marker=$2 pid
  [ -f "$file" ] || return 0
  pid=$(cat "$file")
  if [ -r "/proc/$pid/cmdline" ] && tr '\0' ' ' < "/proc/$pid/cmdline" | grep -q -- "$marker"; then
    kill -- "-$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true
  fi
  rm -f "$file"
}

arm() {
  local minutes=$1
  whole "$minutes"
  pod_identity
  mkdir -p "$WORK"
  stop_job "$TIMER_PID" _fire
  setsid nohup bash "$SELF" _fire "$((minutes * 60))" >> "$TIMER_LOG" 2>&1 < /dev/null &
  echo "$!" > "$TIMER_PID"
  sleep 1
  kill -0 "$(cat "$TIMER_PID")" 2>/dev/null || die "the timer did not start: see $TIMER_LOG"
  echo "armed: pod $RUNPOD_POD_ID is deleted at $(date -u -d "+$minutes minutes" '+%H:%M UTC') ($minutes min)" |
    tee -a "$TIMER_LOG"
}

# The timer itself: wait, delete the pod; if the delete is not accepted, stop it instead.
fire() {
  sleep "$1"
  pod_identity
  local status
  status=$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE "https://api.runpod.io/v2/pods/$RUNPOD_POD_ID" \
    -H "Authorization: Bearer $RUNPOD_API_KEY") || status=000
  echo "$(date -u '+%F %T UTC') DELETE pod $RUNPOD_POD_ID: HTTP $status"
  case "$status" in
    2??) ;;
    *)
      if runpodctl pod stop "$RUNPOD_POD_ID"; then
        echo "$(date -u '+%F %T UTC') runpodctl pod stop: done"
      else
        echo "$(date -u '+%F %T UTC') runpodctl pod stop FAILED: terminate the pod from the console"
      fi
      ;;
  esac
}

stop_ollama() {
  stop_job "$OLLAMA_PID" "ollama serve"
  pkill -x ollama 2>/dev/null || true  # the install script may have started one of its own
  sleep 2
}

serve() {
  local parallel=$1 want found
  whole "$parallel"
  mkdir -p "$WORK"
  want=$(value teacher.ollama_version)
  stop_ollama
  OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NUM_PARALLEL=$parallel OLLAMA_KEEP_ALIVE=-1 \
    setsid nohup ollama serve >> "$WORK/ollama.log" 2>&1 < /dev/null &
  echo "$!" > "$OLLAMA_PID"
  for _ in $(seq 60); do
    found=$(curl -sf "$API/api/version" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])') && break
    sleep 1
  done
  [ "${found:-}" = "$want" ] || die "Ollama answers version '${found:-none}', not $want: see $WORK/ollama.log"
  echo "ollama $found on 127.0.0.1:11434, OLLAMA_NUM_PARALLEL=$parallel"
  warm
}

digest_of() {
  curl -sf "$API/api/tags" | python3 -c '
import json, sys
name = sys.argv[1]
for model in json.load(sys.stdin)["models"]:
    if model["name"] in (name, name + ":latest"):
        print(model["digest"])
        break' "$1"
}

teacher() {
  local dir=$WORK/teacher file model want_bytes want_sha url digest
  file=$(value teacher.file)
  model=$(value teacher.model)
  want_bytes=$(value teacher.bytes)
  want_sha=$(value teacher.sha256)
  url=https://huggingface.co/$(value teacher.repo)/resolve/$(value teacher.revision)/$file
  digest=$(digest_of "$model")
  if [ -z "$digest" ]; then
    mkdir -p "$dir"
    if [ ! -f "$dir/$file" ] || [ "$(stat -c %s "$dir/$file")" != "$want_bytes" ]; then
      curl -fL --retry 5 -C - -o "$dir/$file" "$url"
    fi
    [ "$(stat -c %s "$dir/$file")" = "$want_bytes" ] || die "SIZE MISMATCH $file"
    [ "$(sha256sum "$dir/$file" | cut -d' ' -f1)" = "$want_sha" ] || die "SHA-256 MISMATCH $file"
    echo "ok $file $want_bytes $want_sha"
    grep -qxF "FROM ./$file" "$HERE/Modelfile.teacher" || die "Modelfile.teacher does not name $file"
    cp "$HERE/Modelfile.teacher" "$dir/Modelfile.teacher"
    (cd "$dir" && ollama create "$model" -f Modelfile.teacher)
    digest=$(digest_of "$model")
    [ -n "$digest" ] || die "ollama does not list $model after create"
    rm "$dir/$file"  # Ollama holds its own copy now; the disk is 120 GB
    echo "removed the download ($dir/$file): Ollama's copy remains"
  fi
  echo "$model manifest digest $digest"
  warm
}

# Load the teacher at the runs' num_ctx before any timed call (review of step 2, 2026-12-17): a run's wall clock
# then holds no model load, which would weigh more on a short parallel run than a long one. Ollama keeps a loaded
# runner when a request's runner options match (num_ctx is the only one the runs set). timing.md lists each run's
# largest load_duration, which shows whether a reload happened anyway.
warm() {
  local model num_ctx
  model=$(value teacher.model)
  num_ctx=$(value teacher.settings.num_ctx)
  if [ -z "$(digest_of "$model")" ]; then
    echo "$model is not created yet: nothing to load (pod.sh teacher loads it)"
    return 0
  fi
  curl -sf "$API/api/generate" \
    -d "{\"model\": \"$model\", \"keep_alive\": -1, \"options\": {\"num_ctx\": $num_ctx}}" > /dev/null ||
    die "Ollama did not load $model"
  curl -sf "$API/api/ps" | python3 -c '
import json, sys
for m in json.load(sys.stdin)["models"]:
    print("loaded", m["name"], "context", m.get("context_length"), "size_vram", m.get("size_vram"), "of", m.get("size"))'
}

train_env() {
  mkdir -p "$WORK"
  [ -d "$WORK/train-venv" ] || python3 -m venv "$WORK/train-venv"
  "$WORK/train-venv/bin/pip" install -q -U pip
  "$WORK/train-venv/bin/pip" install -q -U unsloth "transformers>=5" torchvision pillow
  "$WORK/train-venv/bin/pip" freeze > "$WORK/pip-freeze-train.txt"
  echo "train venv ready; versions in $WORK/pip-freeze-train.txt"
}

export_step() {
  mkdir -p "$WORK/export"
  EXPORT_DIR=$WORK/export bash "$EXPORT_SH" "$1"
}

gpu_watch() {
  mkdir -p "$WORK"
  stop_job "$WATCH_PID" nvidia-smi
  setsid nohup nvidia-smi --query-gpu=memory.used --format=csv -l 5 >> "$WORK/gpu-memory.csv" 2>&1 < /dev/null &
  echo "$!" > "$WATCH_PID"
  echo "writing $WORK/gpu-memory.csv"
}

case "${1:-}" in
  deadman) arm "${2:-}" ;;
  deadman-status)
    if [ -f "$TIMER_PID" ] && kill -0 "$(cat "$TIMER_PID")" 2>/dev/null; then
      echo "a timer is running (pid $(cat "$TIMER_PID"))"
    else
      echo "NO TIMER IS RUNNING"
    fi
    if [ -f "$TIMER_LOG" ]; then tail -n 5 "$TIMER_LOG"; fi
    ;;
  _fire) fire "$2" ;;
  ollama)
    version=$(value teacher.ollama_version)
    curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=$version sh
    serve 1
    ;;
  ollama-restart) serve "${2:-}" ;;
  ollama-stop) stop_ollama; echo "ollama stopped" ;;
  warm) warm ;;
  teacher) teacher ;;
  train-env) train_env ;;
  export-tools) command -v uv >/dev/null || pip install -q uv; export_step tools ;;
  weights) export_step weights ;;
  gpu-watch) gpu_watch ;;
  done)
    arm "${2:-}"
    echo "copy the files to the laptop, then terminate the pod from the console"
    ;;
  *)
    usage
    exit 2
    ;;
esac
