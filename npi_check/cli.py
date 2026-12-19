"""Command line validation of a saved identifier."""

import os
import stat
import sys

USAGE = "usage: python3 -B -m npi_check FILE\n"
HELP = USAGE + "Check one saved 10-digit identifier and print npi or error.\n"


def read_file(path: str) -> tuple[str, bytes]:
    if stat.S_ISLNK(os.lstat(path).st_mode):
        return "symlink", b""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        return "file", os.read(fd, 65)
    finally:
        os.close(fd)


def payload_sum(nine: str) -> int:
    total = 24
    for index, char in enumerate(nine):
        digit = ord(char) - ord("0")
        product = digit * 2 if (8 - index) % 2 == 0 else digit
        total += product // 10 + product % 10
    return total


def main(argv: "list[str] | None" = None, stdout: object = None,
         stderr: object = None, reader: object = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if stdout is None:
        stdout = sys.stdout
    if stderr is None:
        stderr = sys.stderr
    if reader is None:
        reader = read_file
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        stdout.write(HELP)
        return 0
    if (len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-")
            or "\n" in argv[0] or "\r" in argv[0]):
        stderr.write(USAGE)
        return 2
    try:
        kind, data = reader(argv[0])
    except OSError:
        code = "unreadable"
    else:
        if kind == "symlink":
            code = "symlink"
        elif len(data) > 64:
            code = "too-large"
        else:
            if data.endswith(b"\n"):
                data = data[:-1]
            if any(byte < 48 or byte > 57 for byte in data):
                code = "bad-char"
            elif len(data) != 10:
                code = "bad-length"
            else:
                digits = data.decode("ascii")
                check = (10 - payload_sum(digits[:9]) % 10) % 10
                if ord(digits[9]) - 48 == check:
                    stdout.write("npi " + digits + "\n")
                    return 0
                code = "bad-check"
    stdout.write("error " + code + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
