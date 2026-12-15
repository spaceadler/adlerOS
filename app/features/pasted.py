"""Pictures pasted into a terminal, from the clipboard of the device you're
at: kept on the machine for a day, where the shell can read them."""
import os
import secrets
import time

from features.files import PLACES, place_host



PASTED = ".pasted"  # at the top of User
PASTED_KEEP = 24 * 3600
PASTED_LIMIT = 25 * 1024 * 1024


def picture_type(data):
    """A picture's file ending, by what's in it; None for anything else."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    return ".webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None


def keep_picture(data, suffix):
    """A pasted picture as a file only you can read, and its path on the
    machine (the shell's there, not in this container). Ones from before
    yesterday go."""
    folder = PLACES["user"].resolve() / PASTED
    if folder.is_symlink():
        raise OSError(f"{PASTED} is a link")
    folder.mkdir(mode=0o700, exist_ok=True)
    for old in folder.iterdir():
        try:
            if old.is_file() and time.time() - old.lstat().st_mtime > PASTED_KEEP:
                old.unlink()
        except OSError:
            continue
    name = f"pasted-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}{suffix}"
    fd = os.open(folder / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return f"{place_host('user')}/{PASTED}/{name}"
