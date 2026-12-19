"""Check project files without creating artifacts."""

import os
import sys


def classify(name: str, is_symlink: bool, is_dir: bool, is_file: bool,
             read: object) -> str:
    if is_symlink or name == "__pycache__":
        return "error"
    if name == ".git" and (is_dir or is_file):
        return "skip"
    if is_dir:
        return "dir"
    if not is_file:
        return "error"
    try:
        data = read()
        if b"\0" in data:
            return "error"
        data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return "error"
    return "file"


def scan(root: str) -> bool:
    try:
        with os.scandir(root) as entries:
            for entry in entries:
                def read() -> bytes:
                    with open(entry.path, "rb") as source:
                        return source.read()
                kind = classify(entry.name, entry.is_symlink(),
                                entry.is_dir(follow_symlinks=False),
                                entry.is_file(follow_symlinks=False), read)
                if kind == "error" or (kind == "dir" and not scan(entry.path)):
                    return False
    except OSError:
        return False
    return True


if __name__ == "__main__":
    sys.exit(0 if scan(".") else 1)
