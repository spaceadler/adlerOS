"""Messages a day, turned off in Metrics and on again (chats_sync.py). While
it's off nothing is counted or read back. Only where that began is kept, as
"off" in the table here, so that what came since can be read later: nothing is
missing then, and nothing counts twice. A gap with no beginning is a chat that
was new in that time."""


def began(db, since):
    """Counting is off, from this place in Synapse's news."""
    db.execute("INSERT OR IGNORE INTO here VALUES ('off', ?)", (since or "",))


def new_chat(db, room, since):
    if since:  # else everything is new, and read from its first day anyway
        db.execute("INSERT INTO gaps (room, at, until) VALUES (?, '', '')", (room,))


def ended(db, since):
    """Counting is on: what came while it was off is still to be read, back from here."""
    was = db.execute("SELECT value FROM here WHERE key = 'off'").fetchone()
    if not was:
        return
    whole = {room for room, in db.execute("SELECT room FROM gaps WHERE at = ''")}
    db.execute("DELETE FROM here WHERE key = 'off'")
    db.execute("DELETE FROM gaps WHERE at = ''")
    if since and since != was[0]:
        rooms = db.execute("SELECT room FROM sides").fetchall()
        db.executemany("INSERT INTO gaps (room, at, until) VALUES (?, ?, ?)", [(room, since, "" if room in whole else was[0]) for room, in rooms])


def forget(db):
    """The messages a day. On again, they're all counted anew from the first."""
    db.executescript("DELETE FROM days; DELETE FROM gaps; INSERT OR REPLACE INTO here VALUES ('off', '');")
