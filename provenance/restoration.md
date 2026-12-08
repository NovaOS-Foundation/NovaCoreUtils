# Access CUT and restore lot 01 histories

[Français](restauration.md) · [SHA register](branches.md) · [Provenance](README.en.md)

Register names remain lookup keys for `tools/port.py` and [sources.json](sources.json). For an old `tree/sources/…` link, look up its suffix in the register. Old branch bookmarks may stop working. Building ordinary commands from main does not require the archived ports.

## Dependencies available on GitHub

The NovaOS integration pins NovaCoreUtils [`543aeb997dc2edca011e4ed5123c615a3c9eeb27`](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27). It remains an ancestor of main. Use a full repository or verify that a shallow copy contains this commit.

For CUT, run this check in NovaCoreUtils. The archive tag retains the lab commit. It grants no stable release or ordinary execution status. Stop on any mismatch and leave the tag unchanged.

```sh
set -eu
git fetch --no-tags https://github.com/NovaOS-Foundation/NovaCoreUtils.git \
  refs/tags/archive/cut-main:refs/tags/archive/cut-main
test "$(git rev-parse 'refs/tags/archive/cut-main^{commit}')" = d6f459e64b48bb3dfc6ef068b39308d23c481cfc
test "$(git rev-parse 'd6f459e64b48bb3dfc6ef068b39308d23c481cfc:components/cut')" = 43cc01c042fca5abf1aa357f6407b24eab6c378c
```

The assembly lock still applies. The NovaOS verifier expects SHA-256 `692240adcf02be8ce91cb500af14af6fda0058a664275e972a65ccd2056882a5` for the contents of `components/cut`. Keep the logical key `lab/cut-main`.

## Restore the 28 source projections

1. Find the key, original NovaOS revision and projected SHA in the register. The [commit map](history.json) records exclusions. A recorded SHA alone cannot retrieve archived objects.
2. Ask the authorised custodian to restore private set 01C. Follow its `REPRISE.md` instructions and check the digests of all three encrypted archives. Run `restaurer.py` with a fresh private destination. Require a full Git integrity check and matching records for all 75 tips, 409 commits and 5,848 objects. Keep the key and private material outside repositories intended for publication.
3. Set `ARCHIVE` to the absolute path of the restored bare `NovaCoreUtils.git`. In a fresh private working copy of main, retrieve CUT as above. Import only the previously distributed references from the restored snapshot under `refs/remotes/origin`. Never mirror the private repository to a server.

```sh
set -eu
: "${ARCHIVE:?}"
git fetch --no-tags --no-write-fetch-head "$ARCHIVE" \
  'refs/remotes/origin/sources/*:refs/archive/lot01/sources/*'
python3 - <<'PY'
import json, pathlib, subprocess

def resolve(ref):
    return subprocess.check_output(
        ["git", "rev-parse", "--verify", ref + "^{commit}"], text=True
    ).strip()

for key, row in json.loads(pathlib.Path("provenance/sources.json").read_text()).items():
    if key == "main":
        ref = row["projection"]
    elif key == "lab/cut-main":
        ref = "refs/tags/archive/cut-main"
    else:
        ref = "refs/archive/lot01/" + key
    if resolve(ref) != row["projection"]:
        raise SystemExit(key)
PY
git fsck --full --strict
```

To inspect one projection, use `git -C "$ARCHIVE" show SHA:path` with the recorded SHA and desired path. The [historical recipes](../docs/reproduction.en.md) and `tests/verify_history.py` also require original NovaOS objects. Suspend those checks if the archives are unavailable. Recovery does not resume a port or lift the OD freeze.
