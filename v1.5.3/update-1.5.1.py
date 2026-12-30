"""Informational update. Existing Noctalia settings belong to the user."""
import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    phase = parser.add_mutually_exclusive_group(required=True)
    for name in ("check", "apply", "verify"):
        phase.add_argument("--" + name, action="store_true")
    parser.parse_args()
