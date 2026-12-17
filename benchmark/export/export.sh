#!/usr/bin/env bash
# The export of the publisher's Qwen3.5-4B weights to a q4_k_m GGUF, loaded into Ollama
# (Phase 2 IMPLEMENTATION doc §8; planning/05 §4.5; planning/09 F4). Phase 4 runs the same steps on the rented
# machine for the fine-tuned arm, so both local arms come from the publisher's weights through one path.
#
# Every tool lives outside the project's environment, under $EXPORT_DIR (default ~/nc-export), never in uv.lock.
# Nothing here is a model call; nothing is sent anywhere but the downloads. Model files are never committed
# (.gitignore: *.gguf). The record of a run is benchmark/export/record.md.
#
# Usage: benchmark/export/export.sh <step>, one step at a time:
#   weights   download every file of the pinned revision; check each size, and the SHA-256 where the tree gives one
#   tools     clone llama.cpp at $LLAMA_TAG, fetch its ubuntu-x64 CPU tarball, make the converter's venv
#   convert   safetensors -> bf16 GGUF, the text model only (no --mmproj), under /usr/bin/time -v
#   quantize  bf16 -> Q4_K_M with llama-quantize from the same tag
#   inspect   the GGUF's SHA-256 and its tensor-type counts, through the tag's own gguf-py reader
#   load      `ollama create` from benchmark/export/Modelfile (run from the folder holding the GGUF)
set -euo pipefail

REPO=Qwen/Qwen3.5-4B
REVISION=851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a
LLAMA_TAG=b12931            # the newest build at least 7 days old on 2026-12-09 that registers Qwen3.5 (§8.1 step 2)
LLAMA_COMMIT=cdaf1d9e8741c7e859ff88ed99d737737d3e2a64
TARBALL_SHA256=f4c0dab286fa2fa5a9ed515f19d518c05eaf819ff2b06a86844e71b66418a92f
MODEL_NAME=${MODEL_NAME:-nc-qwen3.5-4b-base}
# Phase 4 (its IMPLEMENTATION doc §13): which folder `convert` reads and the prefix of the GGUF names. With
# neither set, every command is the Phase 2 one. `weights` still downloads only the pinned base revision.
EXPORT_WEIGHTS=${EXPORT_WEIGHTS:-weights}
EXPORT_NAME=${EXPORT_NAME:-base}
EXPORT_DIR=${EXPORT_DIR:-$HOME/nc-export}
HERE=$(cd "$(dirname "$0")" && pwd)
OLLAMA=${OLLAMA:-ollama}

cd "$EXPORT_DIR"

case "${1:-}" in
  weights)
    mkdir -p weights
    curl -sf "https://huggingface.co/api/models/$REPO/tree/$REVISION?recursive=true" -o tree.json
    python3 -c "
import json
for e in json.load(open('tree.json')):
    if e['type'] == 'file': print(e['path'], e['size'], (e.get('lfs') or {}).get('oid', '-'))
" | while read -r path size oid; do
      out="weights/$path"
      if [ ! -f "$out" ] || [ "$(stat -c %s "$out")" != "$size" ]; then
        curl -sfL --retry 5 -C - -o "$out" "https://huggingface.co/$REPO/resolve/$REVISION/$path"
      fi
      [ "$(stat -c %s "$out")" = "$size" ] || { echo "SIZE MISMATCH $path"; exit 1; }
      sha=$(sha256sum "$out" | cut -d' ' -f1)
      if [ "$oid" != "-" ] && [ "$sha" != "$oid" ]; then echo "SHA-256 MISMATCH $path"; exit 1; fi
      echo "ok $path $size $sha"
    done | tee weights-check.txt
    ;;
  tools)
    [ -d llama.cpp ] || git clone -q --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp.git
    [ "$(git -C llama.cpp rev-parse HEAD)" = "$LLAMA_COMMIT" ] || { echo "llama.cpp is not at $LLAMA_COMMIT"; exit 1; }
    tarball="llama-$LLAMA_TAG-bin-ubuntu-x64.tar.gz"
    [ -f "$tarball" ] || curl -sfL -o "$tarball" \
      "https://github.com/ggml-org/llama.cpp/releases/download/$LLAMA_TAG/$tarball"
    echo "$TARBALL_SHA256  $tarball" | sha256sum -c -
    mkdir -p bin && tar -xzf "$tarball" -C bin
    [ -d venv ] || uv venv -q --python 3.12 venv
    VIRTUAL_ENV=$EXPORT_DIR/venv uv pip install -q --index-strategy unsafe-best-match \
      -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt
    VIRTUAL_ENV=$EXPORT_DIR/venv uv pip freeze > pip-freeze.txt
    sha256sum llama.cpp/convert_hf_to_gguf.py
    ;;
  convert)
    /usr/bin/time -v venv/bin/python llama.cpp/convert_hf_to_gguf.py "$EXPORT_WEIGHTS" \
      --outtype bf16 --outfile "${EXPORT_NAME}-bf16.gguf" 2>&1 | tee convert.log
    ;;
  quantize)
    /usr/bin/time -v "bin/llama-$LLAMA_TAG/llama-quantize" "${EXPORT_NAME}-bf16.gguf" "${EXPORT_NAME}-q4_k_m.gguf" Q4_K_M 2>&1 \
      | tee quantize.log
    ;;
  inspect)
    sha256sum "${EXPORT_NAME}-q4_k_m.gguf"
    PYTHONPATH=llama.cpp/gguf-py venv/bin/python -c "
import collections, gguf
r = gguf.GGUFReader('${EXPORT_NAME}-q4_k_m.gguf')
print('architecture', bytes(r.fields['general.architecture'].parts[-1]).decode())
print('tensors', len(r.tensors), 'weights', sum(int(t.n_elements) for t in r.tensors))
for name, n in sorted(collections.Counter(t.tensor_type.name for t in r.tensors).items()):
    print(' ', name, n)
"
    ;;
  load)
    cp "$HERE/Modelfile" Modelfile
    [ "$EXPORT_NAME" = base ] || sed -i "s|^FROM .*|FROM ./${EXPORT_NAME}-q4_k_m.gguf|" Modelfile
    "$OLLAMA" create "$MODEL_NAME" -f Modelfile
    ;;
  *)
    sed -n '2,17p' "$0"
    exit 2
    ;;
esac
