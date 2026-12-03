#!/usr/bin/python3
"""Verify the built CLI against files typical of a Wine prefix."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import tarfile


binary = str(Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory(prefix="fvs2-rpm-check-") as temporary:
    root = Path(temporary) / "prefix with spaces"
    root.mkdir()

    def run(*args):
        return subprocess.run(
            [binary, *args], cwd=root, check=True, text=True,
            capture_output=True, timeout=30,
        ).stdout

    (root / "drive_c").mkdir()
    data = root / "drive_c" / "data.bin"
    original = b"snapshot-data\0" * 100_000
    data.write_bytes(original)
    data.chmod(0o640)
    (root / "drive_c" / "empty").touch()
    (root / "dosdevices").mkdir()
    (root / "dosdevices" / "c:").symlink_to("../drive_c")
    (root / "dosdevices" / "z:").symlink_to("/")

    run("init", "--block-size", "1048576")
    config = json.loads((root / ".fvs2" / "config.json").read_text())
    assert config["block_size"] == 1048576
    assert config["format"] == 3
    run("commit", "-m", "initial snapshot")
    initial = run("states").split()[0]
    assert "dirty=false" in run("status", "--check-dirty")
    assert "nothing to commit" in run("commit", "-m", "unchanged").lower()

    run("branch", "create", "test-branch")
    run("checkout", "test-branch")
    assert "branch=test-branch" in run("status")

    data.write_bytes(b"modified contents")
    data.chmod(0o600)
    (root / "drive_c" / "empty").unlink()
    (root / "dosdevices" / "c:").unlink()
    (root / "dosdevices" / "z:").unlink()
    (root / "extra-after-snapshot").write_text("keep unless --clean was requested")
    assert "dirty=true" in run("status", "--check-dirty")

    run("restore", "-s", initial, "--reset")
    assert data.read_bytes() == original
    assert stat.S_IMODE(data.stat().st_mode) == 0o640
    assert (root / "drive_c" / "empty").is_file()
    assert (root / "drive_c" / "empty").stat().st_size == 0
    assert os.readlink(root / "dosdevices" / "c:") == "../drive_c"
    assert os.readlink(root / "dosdevices" / "z:") == "/"
    assert (root / "extra-after-snapshot").exists()
    run("restore", "-s", initial, "--clean", "--reset")
    assert not (root / "extra-after-snapshot").exists()
    assert "dirty=false" in run("status", "--check-dirty")
    run("checkout", "main")
    run("branch", "delete", "test-branch")
    assert "test-branch" not in run("branch", "list")

print("FVS2 snapshot/restore/permissions/symlinks/branches: PASS")

if len(sys.argv) > 2:
    with tempfile.TemporaryDirectory(prefix="fvs2-legacy-check-") as temporary:
        root = Path(temporary)
        with tarfile.open(sys.argv[2]) as archive:
            archive.extractall(root, filter="data")

        def legacy_run(*args):
            return subprocess.run(
                [binary, *args], cwd=root, check=True, text=True,
                capture_output=True, timeout=30,
            ).stdout

        original = (root / "legacy.txt").read_bytes()
        state = legacy_run("states").split()[0]
        (root / "legacy.txt").write_text("changed under FVS2 0.11\n")
        legacy_run("commit", "-m", "new snapshot in old repository")
        legacy_run("restore", "-s", state, "--reset")
        assert (root / "legacy.txt").read_bytes() == original
        configuration = json.loads((root / ".fvs2" / "config.json").read_text())
        assert configuration.get("format", 1) == 1
    print("FVS2 0.1.5 repository read/append/restore compatibility: PASS")
