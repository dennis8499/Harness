"""Reject personal home paths in Reference text without printing the matching lines."""

import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
# Git grep uses POSIX ERE. Include JSON-escaped separators, but leave placeholders
# and examples such as /users/${userId} alone.
HOME = r'([A-Za-z]:[\\/]+[Uu][Ss][Ee][Rr][Ss][\\/]+|/(Users|home)/)[^\\/<>$%{}"[:space:]|,;:)]+'


def personal_paths(root, *, staged=False):
    cmd = ["git", "grep", "-I", "-l", "-z", "-E"]
    if staged:
        cmd.append("--cached")
    result = subprocess.run([*cmd, "-e", HOME, "--", "Reference/"], cwd=root, stdout=subprocess.PIPE)
    if result.returncode != 1:  # 1 means no matches.
        result.check_returncode()
    return [path.decode("utf-8") for path in result.stdout.split(b"\0") if path]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Read the Git index instead of the working tree")
    paths = personal_paths(ROOT, staged=parser.parse_args().staged)
    for path in paths:
        print(f"{path}: replace personal paths with relative paths or placeholders", file=sys.stderr)
    if paths:
        sys.exit(f"Reference files containing personal paths: {len(paths)}")
    print("Reference path check passed")
