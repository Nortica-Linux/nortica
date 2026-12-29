#!/usr/bin/env bash
# Inspect the actual release ISO before publishing or splitting it.
set -Eeuo pipefail
repo=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
image=${1:?Pass the ISO to check}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
xorriso -osirrox on -indev "$image" -extract /live/filesystem.squashfs "$work/root.squashfs"
read_installer() {
    unsquashfs -cat "$work/root.squashfs" "opt/nortica-install/$1"
}
for path in lib/nortica lib/install-cli lib/version install.sh lib/config.sh deploy/vars.sh deploy/deploy.sh \
        deploy/scripts/{cuda-archive-keyring.gpg,nvidia-repo.sh,user-setup.sh}; do
    read_installer "$path" | cmp - "$repo/$path"
done
read_installer lib/cache/gh.deb > "$work/gh.deb"
echo "76a64c047e63e296c7dc193ec56918dd852b6da8f1dbeeab5e60eb1faed01b7f  $work/gh.deb" | sha256sum -c -
read_installer config/dotfiles/zsh/zprofile > "$work/profile"
[[ $(grep -c 'start-hyprland' "$work/profile") == 1 ]]
read_installer cache/Packages > "$work/packages"
python3 - "$work/packages" <<'PY'
from pathlib import Path
import sys
packages = {}
for block in Path(sys.argv[1]).read_text().strip().split("\n\n"):
    entry = dict(line.split(": ", 1) for line in block.splitlines()
                 if not line.startswith(" ") and ": " in line)
    packages[entry["Package"]] = entry["Version"]
for name in ("nvidia-open", "nvidia-driver", "nvidia-kernel-open-dkms", "nvidia-driver-cuda",
             "libnvidia-allocator1", "libnvidia-egl-gbm1", "libnvidia-egl-wayland21",
             "dkms", "zfs-dkms", "thunar", "hyprland", "systemd-timesyncd"):
    print(name, packages[name])
if packages["nvidia-driver"] != packages["nvidia-kernel-open-dkms"]:
    sys.exit("Driver and DKMS versions do not match")
PY
