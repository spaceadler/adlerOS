"""Small things every part needs: a timestamp, a file only you can read
(written whole), a .env file's KEY=VALUE lines."""
import os
import secrets
import time



def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def write_private(path, text):
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def read_env_file(path):
    """KEY=VALUE lines of a .env-style file, the last one of a KEY, with a
    pair of quotes around the value removed. Only a newline ends a line. The
    helper's agent/shared.py and install.sh's env_value read them the same
    way: change all three together."""
    values = {}
    try:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError:
        return values
    for line in text.split("\n"):
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key or key.startswith("#"):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values
