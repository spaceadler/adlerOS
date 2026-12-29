"""Copies and moves between places, done in the background with their
progress for the page."""
import os
import secrets
import shutil
import threading
import time

from features.files import place_path, unique_name
from features.links import links_moved





# Copies and moves between places take a while: they run as tasks, with
# progress, while the page carries on.
TASKS = {}
_transfers_lock = threading.Lock()


def start_task(label, work):
    task = {"id": secrets.token_hex(8), "label": label, "done": 0, "total": 0, "status": "running",
            "error": None, "started": time.time()}
    with _transfers_lock:
        for old in [k for k, t in TASKS.items() if t["status"] != "running" and time.time() - t["started"] > 600]:
            del TASKS[old]
        TASKS[task["id"]] = task

    def run():
        try:
            work(task)
            task["status"] = "done"
        except OSError as e:
            task["status"], task["error"] = "failed", e.strerror or str(e)
        except Exception as e:  # noqa: BLE001 (it's reported, not swallowed)
            task["status"], task["error"] = "failed", str(e)
    threading.Thread(target=run, daemon=True).start()
    return task


def tree_size(path):
    if path.is_symlink() or not path.is_dir():
        return path.lstat().st_size
    total = 0
    for folder, _, names in os.walk(path):
        for name in names:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass
    return total


def copy_item(src, dst, task):
    """src to dst (which mustn't exist), counting bytes into the task. Links
    are copied as links, never followed."""
    if src.is_symlink():
        os.symlink(os.readlink(src), dst)
    elif src.is_dir():
        dst.mkdir()
        for child in src.iterdir():
            copy_item(child, dst / child.name, task)
        shutil.copystat(src, dst)
    else:
        with open(src, "rb") as a, open(dst, "xb") as b:
            while chunk := a.read(1024 * 1024):
                b.write(chunk)
                task["done"] += len(chunk)
        shutil.copystat(src, dst)


def remove_item(path):
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def transfer(sources, folder, copy, dest=None):
    """Copy or move [(place, path)] into folder; a task. A move inside one
    place is a rename, done at once (None). dest: the folder's place, so that
    links to what's moved go along."""
    def moved(place, src, target):
        if dest:
            links_moved(place_path(place, src), place_path(dest, target))

    if not copy:
        try:
            for place, src in sources:
                target = unique_name(folder, src.name)
                os.rename(src, target)
                moved(place, src, target)
            return None
        except OSError:
            pass  # another disk: copy, then delete
    names = [src.name for _, src in sources]
    label = (f"{'Copying' if copy else 'Moving'} {names[0]}" if len(names) == 1
             else f"{'Copying' if copy else 'Moving'} {len(names)} items")

    def work(task):
        task["total"] = sum(tree_size(src) for _, src in sources if src.exists() or src.is_symlink())
        for place, src in sources:
            if not (src.exists() or src.is_symlink()):
                continue  # moved already, by the rename above
            target = unique_name(folder, src.name)
            try:
                copy_item(src, target, task)
            except BaseException:
                if target.exists() or target.is_symlink():
                    remove_item(target)
                raise
            if not copy:
                remove_item(src)
                moved(place, src, target)
    return start_task(label, work)
