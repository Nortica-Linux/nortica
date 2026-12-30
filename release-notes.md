# Nortica Linux v1.5.2

Fresh installations and the live desktop now remove the broken `bar` placeholder widget and pre-enable **ZFS Info**, **Service Failures**, and **Updates** next to **Workspaces** on the default top bar.

## Upgrading from v1.5.1

Run `sudo nortica --update`. This update leaves your existing Noctalia settings alone. To adopt the new default bar layout manually, remove `"bar"` from your top bar in Noctalia settings and enable **ZFS Info**, **Service Failures**, and **Updates** from the `nortica` plugin source.

## Install

Download both ISO parts into the same directory. To join them, run

```sh
cat nortica-live-amd64-*.iso.part.* > nortica.iso
```

[Installation guide](https://github.com/Nortica-Linux/nortica/blob/main/step-by-step.md)
