#!/usr/bin/env bash
# Independently check the anonymous Pages response, not the build artifact URL.
set -euo pipefail
site="${1%/}/"
[[ "$site" == https://* ]] || { echo 'Expected an HTTPS Pages URL.' >&2; exit 1; }
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
read -r hash name < "$root/media/relive/video.sha256"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
get=(curl --silent --show-error --fail --location --connect-timeout 10 --max-time 35 --retry 5 --retry-delay 3 --retry-all-errors)
"${get[@]}" "$site" -o "$tmp/app.html"
grep -Fq '<title>Orion Workbench</title>' "$tmp/app.html"
"${get[@]}" "${site}watch/?v=$hash" -o "$tmp/watch.html"
grep -Fq '<source src="./orion-workbench-demo.mp4" type="video/mp4">' "$tmp/watch.html"
video="${site}watch/$name"
type=$("${get[@]}" "$video?v=$hash" -o "$tmp/$name" --write-out '%{content_type}')
[[ "$type" == video/mp4* ]] || { echo "Unexpected video MIME type: $type" >&2; exit 1; }
(cd "$tmp" && sha256sum --check "$root/media/relive/video.sha256")
status=$("${get[@]}" "$video" --range 0-4095 -D "$tmp/range.headers" -o "$tmp/range" --write-out '%{http_code}')
[[ "$status" == 206 && $(wc -c < "$tmp/range") -eq 4096 ]]
grep -Eiq '^content-range: bytes 0-4095/[0-9]+' "$tmp/range.headers"
echo "Public MP4 verified (video/mp4, checksum, HTTP 206 seeking): $video"
