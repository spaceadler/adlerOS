"""A small database of one feature's own, in data/, readable only by you."""
import os
import sqlite3
import threading


class Kept:
    """with Kept(path, schema) as db: one at a time, kept when all went well,
    closed after."""

    def __init__(self, path, schema):
        self.path, self.schema, self.lock = path, schema, threading.Lock()

    def __enter__(self):
        self.lock.acquire()
        try:
            os.close(os.open(self.path, os.O_WRONLY | os.O_CREAT, 0o600))  # only yours from the start
            self.db = sqlite3.connect(self.path, timeout=10)
            self.db.executescript(self.schema)
        except BaseException:
            self.lock.release()
            raise
        return self.db

    def __exit__(self, kind, *_):
        try:
            if kind is None:
                self.db.commit()
            self.db.close()
        finally:
            self.lock.release()
