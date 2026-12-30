"""Update /usr/bin/nortica to the quieter v1.5.3 CLI with --verbose support."""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

TARGET = Path("/usr/bin/nortica")
KNOWN_STOCK = {
    "b803a6abe59136269778064d347ba11e3343a3000c64691610371b0c050bc7cb",
    "b38cc46470e4bec3e8dba3a7b78a5b05c307df7d7f0828a10191e764efebe84d",
}
PAYLOAD_SHA256 = "bb5630bd359e582fba40374f81b9062ef270cc21d5a52d0308c6ac3acbf8a7dd"
PAYLOAD = (
    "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"
    "sv2aeOKbwvalF/gofOOM0QfM4b9pTx/p"
)


def decode_payload():
    data = zlib.decompress(base64.b64decode(PAYLOAD))
    if hashlib.sha256(data).hexdigest() != PAYLOAD_SHA256:
        raise RuntimeError("Embedded nortica CLI digest mismatch")
    return data


def check():
    if TARGET.is_symlink() or not TARGET.is_file():
        raise RuntimeError(f"Expected a regular file at {TARGET}")
    current = hashlib.sha256(TARGET.read_bytes()).hexdigest()
    if current not in KNOWN_STOCK and current != PAYLOAD_SHA256:
        raise RuntimeError(f"Refusing to overwrite locally modified {TARGET}")


def apply():
    check()
    data = decode_payload()
    if hashlib.sha256(TARGET.read_bytes()).hexdigest() == PAYLOAD_SHA256:
        return
    with tempfile.NamedTemporaryFile(dir=TARGET.parent, delete=False) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
        temp_path = Path(temp.name)
    try:
        os.chmod(temp_path, 0o755)
        os.replace(temp_path, TARGET)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def verify():
    if TARGET.is_symlink() or not TARGET.is_file():
        raise RuntimeError(f"Missing {TARGET}")
    if hashlib.sha256(TARGET.read_bytes()).hexdigest() != PAYLOAD_SHA256:
        raise RuntimeError(f"Unexpected digest for {TARGET}")
    output = subprocess.run([str(TARGET), "--help"], check=True, text=True, capture_output=True).stdout
    if "--verbose" not in output:
        raise RuntimeError("Updated nortica CLI is missing --verbose")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    phase = parser.add_mutually_exclusive_group(required=True)
    phase.add_argument("--check", action="store_true")
    phase.add_argument("--apply", action="store_true")
    phase.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    try:
        if args.check:
            check()
        elif args.apply:
            apply()
        else:
            verify()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
