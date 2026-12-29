# Publishing a stable Nortica update

1. Set the stable version in `lib/version` without a v prefix. Keep Debian's os-release unchanged.
2. Advance `version` in history.json and append an entry containing `from`, `version`, `summary` and `config_diff`. Use a unified diff with manual instructions for changes to user settings. Leave this field empty when there are none.
3. Add update-VERSION.py. Implement three isolated Python invocations. `--check` validates hardware, available storage, package plans and prerequisites. `--apply` performs only the advertised changes and must be safe to repeat after interruption. `--verify` tests the result. Exit nonzero on any failure. Include a no-op script for informational releases.
4. Never change active user configuration, pull dotfiles or run a blanket distribution upgrade. Reject unexpected APT removals, keep local conffiles and avoid changes outside the snapshotted root. Test failure and retry from each supported baseline.
5. Keep all earlier steps in order. Run the tests and build the release assets in a clean checkout with `python3 release/build.py vVERSION`. Update release-notes.md and push the matching stable tag after validation. The workflow reattests the cumulative set so clients only need the latest release.
6. Verify the published update using a previous installation without GitHub credentials. If the private verifier needs replacement, ship it in a verified update before dropping support for the old verifier.

The transition script is distributed from v1.5.0. Its embedded CLI and the fresh installer share the same baseline. The pinned GitHub CLI package hash comes from GitHub CLI's signed Debian package index. Revalidate it against that index when updating the verifier.
