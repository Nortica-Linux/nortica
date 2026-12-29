#!/usr/bin/python3 -I
"""Migrate a standard DebianZFS installation to Nortica Linux 1.5.0."""
import argparse
import base64
import difflib
import hashlib
import grp
import os
from pathlib import Path
import platform
import pwd
import re
import subprocess
import sys
import tempfile
import types
import zlib

# Filled in by release/build.py. No code is fetched from a moving branch.
ASSETS = {}
STOCK = {
    "help": ("1569ce964b4f5dec95a535c329db99dc7b7a349991e86d2faedb74f08a50876d",
             "ca277b5fe2cfd7effaadcf79770f9ba3f80a1b19afdc8d9a7ceb854346b06d24"),
    "ticket": ("8f6cf8e77c9a026e6d8cd03db3e723f91b40de0e9064a6d41807c7ab88a0c30a",
               "77304fe02d1433c36766e7680d670a2a529d0251155259e0ac79b539b11bcf27"),
}
BASE = "1.5.0"


def module(asset):
    mod = types.ModuleType(asset)
    mod.__file__ = asset
    exec(compile(ASSETS[asset], asset, "exec"), mod.__dict__)
    return mod


def shortcuts(home, apply):
    apps = home / ".local/share/applications"
    checkout = home / ".local/debianzfs-config/scripts/help-shortcuts/pngs"
    for label, (entry_hash, icon_hash) in STOCK.items():
        name = "debianzfs-" + label
        old = apps / (name + ".desktop")
        icon = checkout / (name + ".png")
        new = apps / ("nortica-" + label + ".desktop")
        if old.is_symlink() or icon.is_symlink() or not old.is_file() or not icon.is_file():
            continue
        data = old.read_bytes().replace(b"Icon=" + bytes(icon) + b"\n", b"Icon=" + name.encode() + b"\n")
        if (hashlib.sha256(data).hexdigest() != entry_hash or
                hashlib.sha256(icon.read_bytes()).hexdigest() != icon_hash or os.path.lexists(new)):
            print("Keeping customized launcher", old, flush=True)
            continue
        print("Replace stock shortcut", old, "with", new, flush=True)
        if apply:
            with new.open("xb") as stream:
                stream.write(ASSETS[new.name])
            old.unlink()


def users(apply):
    # Never follow user-controlled paths as root. No user shell or settings file is executed.
    for account in pwd.getpwall():
        if not 1000 <= account.pw_uid < 65534 or not account.pw_dir.startswith("/home/"):
            continue
        pid = os.fork()
        if pid == 0:
            try:
                os.setgroups([])
                os.setgid(account.pw_gid)
                os.setuid(account.pw_uid)
                home = Path(account.pw_dir)
                shortcuts(home, apply)
                active = home / ".config/hypr/hyprland.lua"
                if not apply and str(account.pw_uid) == os.environ.get("SUDO_UID") and active.is_file() and active.stat().st_size < 500000:
                    diff = difflib.unified_diff(active.read_text().splitlines(),
                                                ASSETS["hyprland.lua"].decode().splitlines(),
                                                str(active), "Nortica defaults (review only)", lineterm="")
                    for line in diff:
                        print("".join(c for c in line if c.isprintable()), flush=True)
                os._exit(0)
            except Exception as error:
                print("Skipped desktop changes for", account.pw_name, error, flush=True)
                os._exit(1)
        if os.waitpid(pid, 0)[1]:
            print("Review shortcuts manually for", account.pw_name)


def packages(installed):
    needed = set("curl ca-certificates firmware-iwlwifi firmware-realtek firmware-mediatek "
                 "firmware-atheros firmware-brcm80211".split())
    if "hyprland" in installed:
        needed.update("firmware-sof-signed playerctl brightnessctl brightness-udev openssh-client "
                      "libfuse2t64 thunar thunar-volman thunar-archive-plugin tumbler xarchiver".split())
    if not installed.keys() & {"systemd-timesyncd", "chrony", "ntpsec", "openntpd"}:
        needed.add("systemd-timesyncd")
    return sorted(needed - installed.keys())


def plan(cli, apt, missing):
    output = cli.run(*apt, "-s", "install", *missing, capture=True)
    for line in output.splitlines():
        if line.startswith(("Remv ", "Purg ")) or re.match(r"Inst \S+ \[", line):
            raise RuntimeError("Unexpected package change: " + line)
    return output


def migrate(check):
    cli = module("nortica")
    nv = module("upgrade-nvidia.py")
    require, run = cli.require, cli.run
    require(os.geteuid() == 0, "Run with sudo /usr/bin/python3 -I")
    os.environ.update(PATH="/usr/sbin:/usr/bin:/sbin:/bin", LC_ALL="C", DEBIAN_FRONTEND="noninteractive")
    if cli.VERSION.exists():
        print("Nortica", cli.installed(), "already installed. Use nortica --update.")
        return
    info = platform.freedesktop_os_release()
    require(info["ID"] == "debian" and info.get("VERSION_CODENAME") == "trixie" and
            run("dpkg", "--print-architecture", capture=True) == "amd64", "Requires Debian 13 amd64")
    require(any(Path("/var/log/debianzfs-install").glob("install-*.log")) and
            Path("/etc/systemd/system/zfs-autosnap.service").is_file(),
            "No standard DebianZFS installation detected")
    with cli.lock(), tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        cli.preflight()
        installed = nv.installed()
        missing = packages(installed)
        desktop = "hyprland" in installed
        login = os.environ.get("SUDO_USER")
        add_video = (desktop and login and login != "root" and
                     login not in grp.getgrnam("video").gr_mem)
        if add_video:
            print("Enable backlight controls by adding", login, "to the video group")
        driver = "nvidia-driver" in installed
        require(driver or not {"nvidia-kernel-dkms", "nvidia-open"} & installed.keys(),
                "Incomplete NVIDIA stack")
        if driver:
            with tempfile.TemporaryDirectory(dir="/var/tmp") as directory:
                nv.migrate(Path(directory), True)
        work = Path(tmp)
        deb = work / "gh.deb"
        cli.fetch("https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_linux_amd64.deb", deb)
        require(hashlib.sha256(deb.read_bytes()).hexdigest() ==
                "76a64c047e63e296c7dc193ec56918dd852b6da8f1dbeeab5e60eb1faed01b7f", "Invalid verifier")
        run("dpkg-deb", "-x", deb, work)
        files = {Path("/usr/bin/nortica"): ASSETS["nortica"], cli.GH: (work / "usr/bin/gh").read_bytes()}
        if "hyprland" in installed:
            for label in STOCK:
                name = f"nortica-{label}.png"
                files[Path("/usr/share/pixmaps") / name] = ASSETS[name]
        for path, data in files.items():
            require(not os.path.lexists(path) or
                    (not path.is_symlink() and path.is_file() and path.read_bytes() == data),
                    f"Existing file needs manual review: {path}")
        apt = ["apt-get", "--no-install-recommends", "--no-remove", "-o", "Dpkg::Options::=--force-confold"]
        if missing:
            run(*apt, "-o", "APT::Update::Error-Mode=any", "update")
            preview = plan(cli, apt, missing)
            print(preview, flush=True)
            run(*apt, "-y", "--download-only", "install", *missing)
        if desktop:
            users(False)
        if check or input("Migrate to Nortica 1.5.0 including applicable drivers? [y/N] ").lower() != "y":
            return
        cli.begin(BASE)
        if missing:
            require(plan(cli, apt, missing) == preview, "APT plan changed. Retry migration")
            run(*apt, "-y", "--no-download", "install", *missing)
        if driver:
            with tempfile.TemporaryDirectory(dir="/var/tmp") as directory:
                nv.migrate(Path(directory), False)
        require(not packages(nv.installed()), "Required packages missing")
        for path, data in files.items():
            if not path.exists():
                source = work / path.name
                source.write_bytes(data)
                run("install", "-D", "-m", "644" if path.suffix == ".png" else "755", source, path)
        run(cli.GH, "--version")
        run("/usr/bin/nortica", "--help")
        if not installed.keys() & {"chrony", "ntpsec", "openntpd"}:
            run("systemctl", "enable", "--now", "systemd-timesyncd.service")
        run("timedatectl", "status")
        if desktop:
            Path("/usr/share/desktop-directories").mkdir(exist_ok=True)
            if add_video:
                run("usermod", "-aG", "video", "--", login)
            users(True)
        cli.finish(BASE)
        print("Nortica 1.5.0 installed. Reboot and verify your system before removing the snapshot.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="preflight and download only")
    try:
        migrate(parser.parse_args().check)
    except (OSError, RuntimeError, subprocess.CalledProcessError, EOFError) as error:
        sys.exit(f"Migration stopped: {error}. Check /var/lib/nortica/pending before rebooting.")
