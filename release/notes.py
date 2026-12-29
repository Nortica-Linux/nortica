"""Print the exact image name in the GitHub release instructions."""
from pathlib import Path
import sys

image = sys.argv[1]
notes = Path("release-notes.md").read_text()
if (Path("release-assets") / "REASSEMBLE.txt").exists():
    command = f"cat {image}.part.* > {image}\nsha256sum -c {image}.sha256"
    notes = notes.replace("cat nortica-live-amd64-*.iso.part.* > nortica.iso", command)
    if command not in notes:
        notes += f"\n## Reassemble the ISO\n\n```sh\n{command}\n```\n"
else:
    notes = notes.replace("Download both ISO parts into the same directory. To join them, run",
                          "Verify the downloaded ISO with").replace(
        "cat nortica-live-amd64-*.iso.part.* > nortica.iso", f"sha256sum -c {image}.sha256")
Path("published.md").write_text(notes)
