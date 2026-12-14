"""Share links: a file downloaded without logging in, for a day, a week
or a month (data/share-links.json), looked up by its path at each
download."""
import json
import re
import threading
import time

from core.config import DATA
from features.files import locate



# Copy share link (My Computer): a link that anyone adlerOS answers at all
# (ADLEROS_NETWORKS: your tailnet) can download a file with, no password,
# for a day, a week or a month, or until it's stopped. It names the file by
# its place path, found again at each download, so moving or deleting the
# file ends it. The page makes the link's code (the copy has to happen on
# the click itself: Safari allows no wait for the server first); this keeps it.
SHARES = DATA / "share-links.json"
SHARE_DAYS = (1, 7, 30)
SHARE_MAX = 500
SHARE_TOKEN = re.compile(r"[A-Za-z0-9_-]{22,64}")
_shares_lock = threading.Lock()


def shares():
    """The links still running: {token: {"path", "until"}}."""
    try:
        got = json.loads(SHARES.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(got, dict):
        return {}
    now = time.time()
    return {t: s for t, s in got.items() if isinstance(s, dict) and isinstance(s.get("path"), str)
            and isinstance(s.get("until"), (int, float)) and s["until"] > now}


def share_paths():
    """{place path: when its last link runs out}, for the Files listing."""
    found = {}
    for link in shares().values():
        found[link["path"]] = max(found.get(link["path"], 0), link["until"])
    return found


def share_file(token):
    """The file a running link is for, else None."""
    link = shares().get(token)
    if not link:
        return None
    _, real = locate(link["path"])
    return real if real and real.is_file() else None
