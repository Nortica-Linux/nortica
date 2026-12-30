# Nortica Linux v1.5.1

Fresh installations and the live desktop now include the Nortica plugin catalog alongside Noctalia’s official and community catalogs. You can install **Nortica Ticket** from the plugin store.

## Upgrading from v1.5.0

Run `sudo nortica --update`. This update leaves your desktop settings alone. To add the catalog manually, use `https://github.com/Nortica-Linux/noctalia-plugins` as a Git source in Noctalia.

## Install

Download both ISO parts into the same directory. To join them, run

```sh
cat nortica-live-amd64-*.iso.part.* > nortica.iso
```

[Installation guide](https://github.com/Nortica-Linux/nortica/blob/main/step-by-step.md)
