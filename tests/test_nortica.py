"""No host services or disks are changed by these tests."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, call

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    loader = importlib.machinery.SourceFileLoader(path.stem, str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    result = importlib.util.module_from_spec(spec)
    loader.exec_module(result)
    return result


class NorticaTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cli = load(ROOT / "lib/nortica")
        self.cli.STATE = self.root
        self.cli.VERSION = self.root / "version"
        self.cli.VERSION.write_text("1.5.0\n")
        self.migration = load(ROOT / "release/migration.py")
        self.steps = [{"from": a, "version": b, "summary": b, "config_diff": "+ manual",
                       "sha256": sha256(b.encode()).hexdigest()}
                      for a, b in [("1.5.0", "1.6.0"), ("1.6.0", "1.10.0")]]
        self.manifest = {"version": "1.10.0", "updates": self.steps}

    def test_release_bundle_and_tag_guard(self):
        builder = load(ROOT / "release/build.py")
        builder.OUT = self.root / "assets"
        with self.assertRaises(ValueError):
            builder.build("invalid")
        version = (ROOT / "lib/version").read_text().strip()
        builder.build("v" + version)
        if version != self.cli.BASE:
            self.assertEqual(list(builder.OUT.iterdir()), [])
            return
        self.assertEqual([p.name for p in builder.OUT.iterdir()], ["debianzfs-to-nortica.py"])
        self.assertTrue((self.root / "update-feed/updates.json").is_file())
        script = load(builder.OUT / "debianzfs-to-nortica.py")
        self.assertEqual(script.module("nortica").WORKFLOW, self.cli.WORKFLOW)
        self.assertEqual(script.module("upgrade-nvidia.py").ROOT, self.cli.ROOT)
        self.assertEqual(script.ASSETS["nortica"], (ROOT / "lib/nortica").read_bytes())

    def test_future_release_only_builds_feed(self):
        builder = load(ROOT / "release/build.py")
        builder.ROOT = self.root
        builder.OUT = self.root / "downloads"
        for folder in ("lib", "release"):
            (self.root / folder).mkdir()
        (self.root / "lib/nortica").symlink_to(ROOT / "lib/nortica")
        (self.root / "lib/version").write_text("1.10.0")
        (self.root / "release/history.json").write_text(json.dumps(self.manifest))
        for step in self.steps:
            (self.root / "release" / ("update-" + step["version"] + ".py")).write_text(step["version"])
        builder.build("v1.10.0")
        self.assertEqual(list(builder.OUT.iterdir()), [])
        feed = self.root / "update-feed"
        self.assertEqual(json.loads((feed / "updates.json").read_text()), self.manifest)
        self.assertEqual({p.name for p in feed.glob("*.py")}, {"update-1.6.0.py", "update-1.10.0.py"})

    def test_sequential_history(self):
        self.assertEqual(self.cli.chain(self.manifest, "1.6.0", "1.10.0"), self.steps[1:])
        for current in ("1.7.0", "1.11.0", "1.6.0-rc"):
            with self.assertRaises(RuntimeError):
                self.cli.chain(self.manifest, current, "1.10.0")
        self.steps.pop(0)
        with self.assertRaises(RuntimeError):
            self.cli.chain(self.manifest, "1.5.0", "1.10.0")

    def test_attestation_constraints(self):
        with patch.object(self.cli, "run") as run:
            self.cli.verify(self.root / "file", self.root / "bundle", "v1.6.0")
            args = run.call_args.args
            self.assertIn("--deny-self-hosted-runners", args)
            self.assertEqual(args[args.index("--repo")+1], "Nortica-Linux/nortica")
            self.assertEqual(args[args.index("--source-ref")+1], "refs/tags/v1.6.0")
            self.assertEqual(args[args.index("--signer-workflow")+1],
                             "Nortica-Linux/nortica/.github/workflows/live-image.yml")
            self.assertNotIn("GH_TOKEN", run.call_args.kwargs["env"])
            self.assertTrue(run.call_args.kwargs["quiet"])
            self.cli.verify(self.root / "file", self.root / "bundle", "v1.6.0", verbose=True)
            self.assertFalse(run.call_args.kwargs["quiet"])

    def test_quiet_default_and_verbose_output(self):
        cli = self.cli
        def run(*args, **kwargs):
            if args[0] == "curl":
                return json.dumps(dict(tag_name="v1.10.0", prerelease=False, draft=False))
        def fetch(url, path):
            path.write_text(json.dumps(self.manifest) if path.name == "updates.json"
                            else path.name.removeprefix("update-").removesuffix(".py"))
        with patch.object(cli, "run", run), patch.object(cli, "fetch", fetch):
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.update(True)
            quiet_out = buf.getvalue()
            self.assertIn("Nortica 1.5.0 -> 1.10.0 (2 updates available)", quiet_out)
            self.assertNotIn("+ manual", quiet_out)
            self.assertIn("nortica --check -v", quiet_out)

            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.update(True, verbose=True)
            verbose_out = buf.getvalue()
            self.assertIn("Installed Nortica 1.5.0", verbose_out)
            self.assertIn("+ manual", verbose_out)

            cli.VERSION.write_text("1.10.0\n")
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.update(True)
            self.assertEqual(buf.getvalue().strip(), "Nortica 1.10.0 is up to date.")

    def test_check_tampering_and_interrupted_retry(self):
        cli = self.cli
        commands = []
        def run(*args, **kwargs):
            commands.append(args)
            if args[0] == "curl":
                return json.dumps(dict(tag_name="v1.10.0", prerelease=False, draft=False))
            if args[0] == "findmnt":
                return cli.ROOT
            if args[0] == "zpool":
                return "ONLINE"
            if args[-1] == "--apply" and fail:
                raise RuntimeError("interrupted")
        def fetch(url, path):
            self.assertEqual(url, "https://raw.githubusercontent.com/Nortica-Linux/nortica/updates/v1.10.0/" + path.name)
            path.write_text(json.dumps(self.manifest) if path.name == "updates.json"
                            else path.name.removeprefix("update-").removesuffix(".py"))
        with patch.object(cli, "run", run), patch.object(cli, "fetch", fetch), \
                patch("builtins.input", return_value="y"), patch.object(cli.shutil, "disk_usage") as disk:
            disk.return_value.free = 1 << 20
            with self.assertRaisesRegex(RuntimeError, "GiB"):
                cli.preflight()
            disk.return_value.free = 1 << 34
            fail = True
            cli.update(True)
            with patch.object(cli, "verify", side_effect=RuntimeError("bad provenance")):
                with self.assertRaisesRegex(RuntimeError, "provenance"):
                    cli.update(False)
            with patch.dict(self.steps[1], sha256="wrong"):
                with self.assertRaisesRegex(RuntimeError, "digest"):
                    cli.update(False)
            self.assertFalse((cli.STATE / "pending").exists())
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                cli.update(False)
            self.assertEqual(cli.installed(), "1.5.0")
            fail = False
            cli.update(False)
            cli.update(False)
            self.assertEqual(cli.installed(), "1.10.0")
            self.assertEqual(sum(cmd[:2] == ("zfs", "snapshot") for cmd in commands), 2)
            self.assertFalse((cli.STATE / "pending").exists())

    def test_clock_requires_sync(self):
        with patch.object(self.cli, "run", return_value="no") as run, patch("time.sleep"):
            with self.assertRaisesRegex(RuntimeError, "RTC unchanged"):
                self.cli.windows_time()
            self.assertNotIn(call("timedatectl", "set-local-rtc", "1"), run.mock_calls)
            run.return_value = "yes"
            self.cli.windows_time()
            run.assert_any_call("timedatectl", "set-local-rtc", "1")

    def test_migration_profile_and_apt_guard(self):
        self.assertNotIn("thunar", self.migration.packages({}))
        desktop = self.migration.packages({"hyprland": "1", "chrony": "2"})
        self.assertIn("thunar", desktop)
        self.assertNotIn("systemd-timesyncd", desktop)
        for plan in ("Remv zfs-dkms", "Inst linux-image-amd64 [6.1] (6.2)"):
            with patch.object(self.cli, "run", return_value=plan), self.assertRaises(RuntimeError):
                self.migration.plan(self.cli, ["apt-get"], ["curl"])

    def test_stock_only_shortcuts(self):
        for kind in ("stock", "modified", "symlink", "custom-icon", "collision"):
            home = self.root / kind
            directory = home / ".local/share/applications"
            directory.mkdir(parents=True)
            icon = home / ".local/debianzfs-config/scripts/help-shortcuts/pngs/debianzfs-help.png"
            icon.parent.mkdir(parents=True)
            icon.write_bytes(b"custom" if kind == "custom-icon" else b"icon")
            old = directory / "debianzfs-help.desktop"
            new = directory / "nortica-help.desktop"
            if kind == "symlink":
                old.symlink_to(home / "user-file")
            if kind == "collision":
                new.write_bytes(b"custom")
            old.write_text(f"Icon={icon}\n" + ("custom" if kind == "modified" else ""))
            m = self.migration
            m.STOCK = {"help": (sha256(b"Icon=debianzfs-help\n").hexdigest(), sha256(b"icon").hexdigest())}
            m.ASSETS = {new.name: b"new"}
            m.shortcuts(home, False)
            self.assertTrue(old.exists())
            m.shortcuts(home, True)
            self.assertEqual(old.exists(), kind != "stock")
            if kind == "stock":
                self.assertEqual(new.read_bytes(), b"new")
            if kind == "collision":
                self.assertEqual(new.read_bytes(), b"custom")

    def test_update_1_5_3_replaces_stock_cli_and_guards_modifications(self):
        upd = load(ROOT / "release/update-1.5.3.py")
        expected = (ROOT / "lib/nortica").read_bytes()
        self.assertEqual(upd.decode_payload(), expected)
        target = self.root / "nortica"
        upd.TARGET = target
        stock = b"stock"
        upd.KNOWN_STOCK = {sha256(stock).hexdigest()}
        target.write_bytes(stock)
        upd.check()
        upd.apply()
        upd.verify()
        self.assertEqual(target.read_bytes(), expected)
        # Safe to retry after already applied
        upd.check()
        upd.apply()
        upd.verify()
        # Rejects locally modified file
        target.write_bytes(b"custom")
        with self.assertRaises(RuntimeError):
            upd.check()
        # Rejects symlink
        target.unlink()
        target.symlink_to(ROOT / "lib/nortica")
        with self.assertRaises(RuntimeError):
            upd.check()
