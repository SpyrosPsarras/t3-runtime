#!/usr/bin/env bash
# Checks a built runtime image without a network: check-image.sh <image> <homelab|work>
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
image=${1:?image} variant=${2:?homelab or work}
run() {
  docker run --rm --network none --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges \
    --tmpfs /tmp:uid=1000,gid=1000,exec -e HOME=/tmp/home -v "$root:/src:ro" "$image" bash -euc "$1"
}
run 'mkdir -p /tmp/home; bash /src/env/tools/inventory.sh; python3 /src/env/tools/test-cc-safety-net-install.py'
if [[ $variant == homelab ]]; then
  # The homelab image must never carry the work cloud tools; prove the check notices them.
  run 'mkdir -p /tmp/home /tmp/bin
    for tool in az kubelogin; do
      printf "#!/bin/sh\nexit 0\n" >"/tmp/bin/$tool"; chmod 0755 "/tmp/bin/$tool"
      if PATH=/tmp/bin:$PATH bash /src/env/tools/inventory.sh >/dev/null 2>&1; then echo "FAIL: accepted $tool" >&2; exit 1; fi
      rm "/tmp/bin/$tool"
    done'
fi
# The installed Safety Net copy must work on its own, as the entrypoint runs it.
docker run --rm --network none --user 1000:1000 --cap-drop ALL "$image" bash -euc '
  entry=$(env -i HOME=/home/t3 PATH=/usr/local/bin:/usr/bin:/bin /usr/bin/python3 -I -S /opt/cc-safety-net/install.py | tail -n 1)
  [[ -s $entry && $entry == /home/t3/.local/share/pi/cc-safety-net/* ]]'
echo "ok: $variant image"
