#!/usr/bin/env bash
# Stage the watch page only with the exact approved film.
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
mp4=${1:-"$root/media/relive/orion-workbench-demo.mp4"}
read -r expected name < "$root/media/relive/video.sha256"
[[ "$name" == orion-workbench-demo.mp4 && -f "$root/dist/demo/index.html" ]] || {
  echo 'Run npm run build:demo before staging the video.' >&2
  exit 1
}
read -r actual _ < <(sha256sum -- "$mp4")
[[ "$actual" == "$expected" ]] || { echo 'Demo video checksum does not match.' >&2; exit 1; }
mkdir -p "$root/dist/demo/watch"
cp -R "$root/media/relive/watch/." "$root/dist/demo/watch/"
install -m 644 "$mp4" "$root/dist/demo/watch/$name"
