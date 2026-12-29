# Moving to Nortica

## First v1.5.0 build

If you installed the original `20261229T094859Z` image or used the original migration script, the updater looks for metadata in the old Downloads list. Replace only the stock updater once. The commands stop if your installed copy has been modified. Fresh installations from the rebuilt image can skip this step.

```bash
(
  set -e
  echo 'b803a6abe59136269778064d347ba11e3343a3000c64691610371b0c050bc7cb  /usr/bin/nortica' | sha256sum -c -
  file=$(mktemp)
  trap 'rm -f "$file"' EXIT
  curl -fsSL https://raw.githubusercontent.com/Nortica-Linux/nortica/v1.5.0-build.2/lib/nortica -o "$file"
  echo "b38cc46470e4bec3e8dba3a7b78a5b05c307df7d7f0828a10191e764efebe84d  $file" | sha256sum -c -
  sudo install -m 755 "$file" /usr/bin/nortica
  nortica --check
)
```

## Migration

Use the [v1.5.0 migration script](https://github.com/Nortica-Linux/nortica/releases/tag/v1.5.0) on a standard DebianZFS Debian 13 amd64 system. Back up your home directory separately. The recovery snapshot covers the ZFS root. Run `sudo /usr/bin/python3 -I debianzfs-to-nortica.py --check` to preview package changes and configuration suggestions. This can refresh APT indexes and download packages.

The script verifies the installed NVIDIA stack and migrates a supported 550 installation when needed. It preserves active settings, customized shortcuts and configuration checkouts. If a transaction fails, check `/var/lib/nortica/pending` and use ZFSBootMenu snapshot management for recovery before rebooting into a changed system.

To verify the migration script independently, use a current GitHub CLI and the build's attestation bundle.

```sh
curl -fsSLo attestations.jsonl https://raw.githubusercontent.com/Nortica-Linux/nortica/updates/v1.5.0-build.2/attestations.jsonl
gh attestation verify debianzfs-to-nortica.py --repo Nortica-Linux/nortica \
  --bundle attestations.jsonl --source-ref refs/tags/v1.5.0-build.2 \
  --signer-workflow Nortica-Linux/nortica/.github/workflows/live-image.yml \
  --deny-self-hosted-runners
```

## Publishing a stable Nortica update

1. Set the stable version in `lib/version` without a v prefix. Keep Debian's os-release unchanged.
2. Advance `version` in history.json and append an entry containing `from`, `version`, `summary` and `config_diff`. Use a unified diff with manual instructions for changes to user settings. Leave this field empty when there are none.
3. Add update-VERSION.py. Implement three isolated Python invocations. `--check` validates hardware, available storage, package plans and prerequisites. `--apply` performs only the advertised changes and must be safe to repeat after interruption. `--verify` tests the result. Exit nonzero on any failure. Include a no-op script for informational releases.
4. Never change active user configuration, pull dotfiles or run a blanket distribution upgrade. Reject unexpected APT removals, keep local conffiles and avoid changes outside the snapshotted root. Test failure and retry from each supported baseline.
5. Keep all earlier steps in order. Run the tests and build the release assets in a clean checkout with `python3 release/build.py vVERSION`. Update release-notes.md and push the matching stable tag after validation. The workflow stores update files on the updates branch under the release tag. Only ISO files, their checksum and split instructions go into future release downloads. It reattests the cumulative set so clients only need the latest release.
6. Verify the published update using a previous installation without GitHub credentials. If the private verifier needs replacement, ship it in a verified update before dropping support for the old verifier.

The transition script is distributed from v1.5.0. Its embedded CLI and the fresh installer share the same baseline. The pinned GitHub CLI package hash comes from GitHub CLI's signed Debian package index. Revalidate it against that index when updating the verifier.
