"""What the helper's scripts share: reading the settings file, one way for
all of them; and opening the folders adlerOS puts its requests in."""
import os
from pathlib import Path


def own_folder(base, *names):
    """The folder base/names..., each made if it isn't there, for as long as
    this script runs. adlerOS can write in base, so one of names could be a
    link to a folder of yours: that's an OSError. The path returned goes
    through the open folder, so swapping it for a link later does nothing."""
    base.mkdir(parents=True, exist_ok=True)
    fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
    for name in names:
        try:
            os.mkdir(name, dir_fd=fd)
        except FileExistsError:
            pass
        inner = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        os.close(fd)
        fd = inner
    return Path(f"/proc/self/fd/{fd}")


def settings_lines(path):
    """A settings file's lines. Only a newline ends one: Python's own
    splitlines() also breaks at characters a value may hold, which would make
    a setting of what comes after."""
    with open(path, encoding="utf-8", newline="") as f:
        return f.read().removesuffix("\n").split("\n")


def read_env(path):
    """KEY=VALUE lines, the last one of a KEY, with a pair of quotes around
    the value removed. app/core/util.py's read_env_file and install.sh's
    env_value read them the same way: change all three together."""
    values = {}
    try:
        lines = settings_lines(path)
    except OSError:
        return values
    for line in lines:
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key or key.startswith("#"):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def terminal_on(path):
    """Whether this machine allows shells and changes in Root."""
    return read_env(path).get("ADLEROS_TERMINAL", "").lower() in ("on", "yes", "true", "1")
