# Nortica 1.5.0 validation

The local ISO was built with config 1be40f5. The extracted installer and cached
verifier matched their sources, and the NVIDIA driver and open DKMS packages
both reported 620.70.10-1. The live desktop launched Thunar with Super+E.

Two disposable x86-64 UEFI/KVM guests booted the live kernel and initrd with
the ISO attached and a serial test console. The interactive installer used
a fresh 40 GiB virtual disk in each guest. Both installs completed and booted
through ZFSBootMenu from zroot/ROOT/debian. The minimal install used UTC
and the desktop VM used local RTC, the US keyboard and software rendering.
NetworkManager and the Nortica 1.5.0 CLI were present in both guests. After
a service restart in the minimal VM, NTP synchronized and the Windows time
command switched to local RTC. The desktop synchronized without intervention
after 31 seconds. The command timeout was subsequently extended to 90 seconds.

A third VM installed from the December 28 DebianZFS image. The migration
preflight and full run succeeded. A stock Help launcher was replaced. An
edited Ticket launcher and linked Hyprland configuration retained their
checksums. The system had a pre-migration snapshot and reported Nortica 1.5.0.
These checks do not cover a physical GPU or Windows installation.
