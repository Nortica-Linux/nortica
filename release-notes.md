# Nortica Linux v1.5.3

`nortica --check` and `nortica --update` are now quiet by default and print full verification and configuration details only with `-v` / `--verbose`. Fresh installations also name the Nortica Noctalia plugin source **Nortica**.

## Upgrading from v1.5.2

Run `sudo nortica --update` to update `/usr/bin/nortica`. Existing Noctalia settings are preserved; to rename the plugin source from `nortica` to `Nortica`, edit it in Noctalia’s plugin settings or run `nortica --check -v` for the diff.

## Install

Download both ISO parts into the same directory. To join them, run

```sh
cat nortica-live-amd64-*.iso.part.* > nortica.iso
```

[Installation guide](https://github.com/Nortica-Linux/nortica/blob/main/step-by-step.md)
