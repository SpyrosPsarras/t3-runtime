#!/usr/bin/env bash
# The runner image starts its sshd and accepts only the client key: check-image.sh <image>
# epaflix tests the same image with t3-offload (2-k3s/13.t3code/runner/smoke.sh).
set -euo pipefail
image=${1:?image}
docker run --rm --network none --cap-drop ALL "$image" bash -euc '
  k=$(mktemp -d)
  ssh-keygen -q -t ed25519 -N "" -f "$k/client"; ssh-keygen -q -t ed25519 -N "" -f "$k/other"; ssh-keygen -q -t ed25519 -N "" -f "$k/host"
  mv "$k/client.pub" "$k/authorized_keys"
  T3_RUNNER_KEYS=$k bash /usr/local/bin/t3-runner 2>/tmp/sshd.log &
  for _ in $(seq 50); do (exec 3<>/dev/tcp/127.0.0.1/2222) 2>/dev/null && break; sleep 0.2; done
  c() { ssh -i "$1" -p 2222 -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR 127.0.0.1 "$2"; }
  [[ $(c "$k/client" "id -u") == 1000 ]] || { cat /tmp/sshd.log >&2; exit 1; }
  if c "$k/other" true 2>/dev/null; then echo "FAIL: accepted another key" >&2; exit 1; fi'
echo 'ok: runner image'
