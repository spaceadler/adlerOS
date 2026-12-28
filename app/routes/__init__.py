"""Every address the page uses, one file per window. Each file claims its
addresses as it's imported (web/router.py), so importing this imports
them all."""
from . import (books, calendar, car, contacts, documents, files, gallery, home, iptv, jobs,  # noqa: F401
               mail, music, notes, podcasts, radio, session, settings, tasks, terminal, videos)
