#!/usr/bin/env bash
# Explicit allowlist for the public Downloads section.
set -Eeuo pipefail
version=v$(cat lib/version)
cd release-assets
shopt -s nullglob
sums=(nortica-live-amd64-*.iso.sha256)
[[ ${#sums[@]} == 1 ]]
iso=${sums[0]%.sha256}
assets=("$iso.sha256")
if [[ -f $iso ]]; then
    assets+=("$iso")
else
    parts=("$iso".part.[0-9][0-9][0-9])
    (( ${#parts[@]} >= 2 ))
    assets+=("${parts[@]}" REASSEMBLE.txt)
fi
if [[ $version == v1.5.0 ]]; then
    assets+=(debianzfs-to-nortica.py)
fi
for file in "${assets[@]}"; do [[ -s $file ]]; done
if [[ $GITHUB_REF_NAME == "$version" ]]; then
    gh release create "$version" "${assets[@]}" --verify-tag --title "$version" --notes-file ../published.md
elif [[ $GITHUB_REF_NAME == v1.5.0-build.2 && $version == v1.5.0 ]]; then
    # Keep the existing release URL and tag. Upload the replacement before retiring old parts.
    gh release upload "$version" "${assets[@]}" --clobber
    gh release edit "$version" --notes-file ../published.md
    old=nortica-live-amd64-20261229T094859Z.iso
    existing=$(gh release view "$version" --json assets --jq '.assets[].name')
    for file in "$old".part.00{0,1} "$old.sha256" upgrade-nvidia.py upgrade-nvidia.py.sha256 \
        debianzfs-to-nortica.py.sha256 updates.json attestations.jsonl; do
        if grep -Fxq "$file" <<< "$existing"; then
            gh release delete-asset "$version" "$file" --yes
        fi
    done
else
    exit 1
fi
