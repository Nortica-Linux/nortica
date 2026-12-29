# Nortica Linux v1.5.0

Nortica Linux stems from DebianZFS. All DebianZFS fixes and features through v1.4.0 have been merged into Nortica, where development will continue.

The desktop uses Thunar, honors your keyboard and XDG folder settings, and includes laptop audio, brightness and media controls, SSH and AppImage support. This release adds Wi-Fi firmware, the NVIDIA open kernel module stack for supported hardware, new launcher icons and the Nortica updater.

## Fresh installation

Download the ISO and its matching `.iso.sha256`. For split images download all the parts and follow `REASSEMBLE.txt`. Verify the checksum before writing the USB. The installer **erases every selected disk**. The Windows time option only sets the hardware clock convention.

## Migrate from DebianZFS

Use this once on a standard Debian 13 amd64 DebianZFS system with a healthy ZFS root. Earlier Nortica releases are unsupported. Back up important files first. The root recovery snapshot excludes the separate home dataset. Existing settings and symlinks stay in place. Only verified stock Help and Ticket shortcuts and icons are replaced.

Use a new empty directory. Install missing prerequisites with `sudo apt-get install ca-certificates curl python3`. Download and verify the script **before running it as root**. The pinned verifier is extracted locally and needs no GitHub account.

```bash
set -e
base=https://github.com/Nortica-Linux/nortica/releases/download/v1.5.0
curl -fsSLO "$base/debianzfs-to-nortica.py"
curl -fsSLO "$base/attestations.jsonl"
curl -fsSL https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_linux_amd64.deb -o gh.deb
echo '76a64c047e63e296c7dc193ec56918dd852b6da8f1dbeeab5e60eb1faed01b7f  gh.deb' | sha256sum -c -
dpkg-deb -x gh.deb verifier
verifier/usr/bin/gh attestation verify debianzfs-to-nortica.py \
  --bundle attestations.jsonl --repo Nortica-Linux/nortica \
  --signer-workflow Nortica-Linux/nortica/.github/workflows/live-image.yml \
  --source-ref refs/tags/v1.5.0 --deny-self-hosted-runners
sudo /usr/bin/python3 -I debianzfs-to-nortica.py --check
sudo /usr/bin/python3 -I debianzfs-to-nortica.py
```

The check can refresh package indexes and download packages. Migration automatically replaces the supported NVIDIA 550 stack. Unsupported hardware, custom drivers, conflicting package transactions or insufficient space can stop the upgrade. Save your work and **only reboot after success**. On failure check `/var/lib/nortica/pending` for the snapshot name. If recovery is needed use ZFSBootMenu snapshot management to clone and boot that snapshot.

## After installation or migration

- `nortica --version` shows your release.
- `nortica --check` previews fixes and suggested configuration changes.
- `nortica --update` installs verified Nortica releases in order. Review the prompt and apply any suggested configuration edits yourself. Keep using APT for ordinary Debian updates.
- `nortica --enable-windows-time` enables NTP, waits for synchronization and sets local hardware time for Windows. UTC is the default and avoids daylight-saving and timezone issues. To restore it after synchronization run `sudo timedatectl set-local-rtc 0`.

[Wiki](https://docs.nortica.org/wiki/) · [Report an issue](https://github.com/Nortica-Linux/nortica/issues/new)
