#!/usr/bin/env bash
# Every image input changes the tag of the images it enters, and nothing else does.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -r "$root/env" "$root/runner" "$root/versions.env" "$tmp/"
tag() { bash "$tmp/env/tools/runtime-tag.sh" "$1"; }
homelab=$(tag homelab) work=$(tag work) runner=$(tag runner)
[[ $homelab != "$work" && $runner != "$homelab" && $runner != "$work" ]]
for invalid in '' mixed invalid; do
  if tag "$invalid"; then echo "FAIL: accepted variant '$invalid'" >&2; exit 1; fi
done
inputs() { sed -n 's/^!//p' "$1" | grep -v '/$'; }
for input in $(inputs "$root/env/Dockerfile.dockerignore") env/Dockerfile.dockerignore; do
  printf '\n' >>"$tmp/$input"
  next_homelab=$(tag homelab) next_work=$(tag work)
  [[ $next_homelab != "$homelab" && $next_work != "$work" ]] || { echo "FAIL: $input is not in the runtime tag" >&2; exit 1; }
  homelab=$next_homelab work=$next_work
done
runner=$(tag runner)
for input in $(inputs "$root/runner/Dockerfile.dockerignore") runner/Dockerfile runner/Dockerfile.dockerignore; do
  printf '\n' >>"$tmp/$input"
  next=$(tag runner)
  [[ $next != "$runner" ]] || { echo "FAIL: $input is not in the runner tag" >&2; exit 1; }
  runner=$next
done
homelab=$(tag homelab)
printf '\n' >>"$tmp/env/tools/inventory.sh"
[[ $(tag homelab) == "$homelab" && $(tag runner) == "$runner" ]]
echo 'ok: tags follow exactly the files that enter each image'
