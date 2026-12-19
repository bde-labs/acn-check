import os
import stat
import sys


USAGE = "usage: acn-check FILE\n"


def verdict(path):
    try:
        info = os.lstat(path)
    except OSError:
        return "unreadable", None
    if stat.S_ISLNK(info.st_mode):
        return "symlink", None
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            data = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        return "unreadable", None
    if len(data) == 65:
        return "too-large", None
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(byte != 32 and not 48 <= byte <= 57 for byte in data):
        return "bad-char", None
    if b" " in data:
        parts = data.split(b" ")
        if len(parts) != 3 or any(len(part) != 3 for part in parts):
            return "bad-char", None
        data = b"".join(parts)
    if len(data) != 9:
        return "bad-length", None
    total = sum((data[index] - 48) * (8 - index) for index in range(8))
    if data[8] - 48 != (10 - total % 10) % 10:
        return "bad-check", None
    return None, data.decode("ascii")


def main():
    args = sys.argv[1:]
    if args == ["-h"] or args == ["--help"]:
        sys.stdout.write(USAGE + "Check one saved nine-digit company number.\n")
        return 0
    if len(args) != 1 or (args[0].startswith("-") and args[0] != "-"):
        sys.stderr.write(USAGE)
        return 2
    error, digits = verdict(args[0])
    if error:
        sys.stdout.write("error " + error + "\n")
        return 1
    sys.stdout.write("acn " + digits + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
