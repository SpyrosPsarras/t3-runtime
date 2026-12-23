# t3-runtime

Builds `ghcr.io/spyrospsarras/t3-runtime`, the image of the T3 Code agent pods. Its history comes from [SpyrosPsarras/epaflix](https://github.com/SpyrosPsarras/epaflix), the homelab GitOps repo, where it lived in `2-k3s/13.t3code/`. Nothing here deploys anything.

| Variant | Source | Used by |
| --- | --- | --- |
| `homelab` | `env/` | the homelab agent pod |
| `work` | `env/`, plus azure-cli, kubelogin, Keeper Commander and WireGuard | the work agent pod |
| `runner` | `runner/` | the pods that run heavy builds and tests for the agents |

The images carry tools only. The entrypoint, configuration and other scripts are mounted at `/scripts` from epaflix, which starts every new image with those scripts before it pins it.

## Releases

- `<variant>-inputs-<hash>` names the exact inputs (`env/tools/runtime-tag.sh`). CI publishes it once and never pushes it again.
- `<variant>-latest` points to the build of `main`'s inputs. epaflix pins it by digest, and Renovate moves the pin.
- Pull requests build and check the images but publish nothing.

## Changing something

- CLI pins: `env/tools/package.json`, then `bash env/tools/sync-lock.sh`. Cluster tools: `versions.env`. Renovate updates both.
- A file that a Dockerfile copies must be in its `.dockerignore` allowlist and in `runtime-tag.sh`; `env/tools/runtime-tag.test.sh` fails otherwise.
- A new script contract with epaflix needs two steps: release the image with the old and new behaviour, then change epaflix.

Tests: `bash env/tools/runtime-tag.test.sh` and `python3 env/tools/<name>.test.py`. For a built image: `bash env/tools/check-image.sh <image> <homelab|work>` or `bash runner/check-image.sh <image>`.
