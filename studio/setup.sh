#!/usr/bin/env bash
# One-time setup on Ubuntu/Debian (a Claude Code cloud session works as is). Safe to run again.
#   bash studio/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v apt-get >/dev/null; then
  apt-get update -qq
  apt-get install -y -qq ffmpeg libegl1 libgl1 libgl1-mesa-dri libegl-mesa0 libgles2 fluidsynth fluid-soundfont-gm >/dev/null
fi
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r studio/requirements.txt
# Narrator voice: Kokoro (Apache 2.0). The npm registry copy is used because it is reachable from locked-down networks. The checksum is the registry's own.
if [ ! -f .cache/kokoro/voices.bin ]; then
  mkdir -p .cache/kokoro; T=$(mktemp -d)
  curl -fsSL -o "$T/k.tgz" https://registry.npmjs.org/expo-kokoro/-/expo-kokoro-1.1.9.tgz
  [ "$(openssl dgst -sha512 -binary "$T/k.tgz" | base64 -w0)" = "otFjoa5x5dBDcq8KqAacytbCSzX9o+Agqglh3N96Gak6LwrPtXD8DsxB8/XfNbWuwfNmzCq13oozzLK3OeXQng==" ] || { echo "voice download does not match its checksum"; exit 1; }
  tar -xzf "$T/k.tgz" -C "$T" --wildcards 'package/build/kokoro-quantized.onnx' 'package/build/voices/*'
  mv "$T/package/build/kokoro-quantized.onnx" .cache/kokoro/
  .venv/bin/python - "$T/package/build/voices" <<'P'
import sys, glob, os, numpy as np
v = {os.path.basename(f)[:-4]: np.fromfile(f, dtype=np.float32).reshape(-1, 1, 256) for f in glob.glob(sys.argv[1] + "/*.bin")}
np.savez(".cache/kokoro/voices.npz", **v); os.replace(".cache/kokoro/voices.npz", ".cache/kokoro/voices.bin"); print(len(v), "voices")
P
  rm -rf "$T"
fi
echo "studio ready"
