# Nortica Linux v1.5.0

Nortica Linux stems from DebianZFS. Everything through DebianZFS v1.4.0 has been merged into Nortica, where development continues.

This release brings back Thunar, adds laptop and Wi-Fi fixes, and introduces `nortica --update` and Windows dual-boot clock support.

## Install

Download both ISO parts into the same directory. To join them, run

```sh
cat nortica-live-amd64-*.iso.part.* > nortica.iso
```

[Installation guide](https://github.com/Nortica-Linux/nortica/blob/main/step-by-step.md)

## Migrate from DebianZFS

Back up your files, download `debianzfs-to-nortica.py` and run

```sh
sudo /usr/bin/python3 -I debianzfs-to-nortica.py
```

The script includes the driver checks and any required NVIDIA upgrade. Reboot after it reports success.

[Migration details](https://github.com/Nortica-Linux/nortica/blob/main/release/README.md) · [Already installed the first v1.5.0 build?](https://github.com/Nortica-Linux/nortica/blob/main/release/README.md#first-v150-build)
