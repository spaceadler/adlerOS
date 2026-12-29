"""What the helper's scripts share: reading the settings file, one way for
all of them."""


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
