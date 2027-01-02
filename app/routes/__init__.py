"""Every address the page uses, one file per window. Each file claims its
addresses as it's imported (web/router.py), so importing this imports
them all."""
from . import (ai, around, automations, books, calculator, calendar, car, chats, code, contacts, documents, files, gallery, hass,  # noqa: F401
               home, iptv, jobs, journal, keep, links, live, lookback, mail, map, mcp, metrics, mood, music, news, notes, places, podcasts,
               radio, recipes, search, session, settings, suggest, sync, tasks, terminal, time_part, time_spent, today, torrents, trips, videos,
               websearch)
