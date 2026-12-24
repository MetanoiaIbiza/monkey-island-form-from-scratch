#!/bin/bash
# The speech model: Kokoro-82M v1.0 by hexgrad (Apache-2.0, https://huggingface.co/hexgrad/Kokoro-82M),
# as the ONNX files that belong to kokoro-onnx by thewh1teagle (MIT, https://github.com/thewh1teagle/kokoro-onnx).
# Loads 354 MB into dl/ next to this script and checks them. Can be called again, what is there stays.
set -e
cd "$(dirname "$0")"; mkdir -p dl
FROM=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get() {      # name, bytes, sha256
  if [ ! -f "dl/$1" ] || [ "$(wc -c < "dl/$1")" -ne "$2" ]; then curl -fL --retry 3 -o "dl/$1" "$FROM/$1"; fi
  echo "$3  dl/$1" | sha256sum -c -
}
get kokoro-v1.0.onnx 325532387 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
get voices-v1.0.bin   28214398 bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
