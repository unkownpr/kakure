#!/usr/bin/env bash
# Creates the shared venv inside the named volume (host stays clean). Idempotent.
set -euo pipefail
export PIP_ROOT_USER_ACTION=ignore PIP_DISABLE_PIP_VERSION_CHECK=1
V=/root/.cache/venv2
[ -x $V/bin/python ] || python -m venv $V
$V/bin/pip install -q numpy onnxruntime tokenizers huggingface_hub pyarrow onnx
$V/bin/pip install -q torch --index-url https://download.pytorch.org/whl/cpu
$V/bin/pip install -q transformers sentencepiece protobuf onnxscript
$V/bin/pip list 2>/dev/null | grep -Ei "^(onnx|onnxruntime|tokenizers|numpy|huggingface|torch|transformers|pyarrow) "
