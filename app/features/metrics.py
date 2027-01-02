"""Everything adlerOS counts or compares about you, each said once: what it
is, what it reads, where it shows, what's kept of it, and whether an AI or a
key can ask for it. The page for it is Metrics (features/metrics_page.py), and
each has a switch.

Off means it isn't worked out. Whoever works one out asks here first:

    need("music")       Off when it's off, as if its app weren't set up
    on("music")         to leave it out without a word
    part_on("finished") the same, by a part of looking back or of a year

Where something is counted and kept (calls, places, messages, songs), what's
made from it stops as well. Where an app is only read, each metric reads it by
itself and has its own switch.

Something new that counts about you goes in here too, or tests/server/
test_metrics_register.py says so."""
import json
from dataclasses import dataclass

from core.config import DATA
from core.util import write_private

FILE = DATA / "metrics.json"   # {"off": [ids]}
KIND = "suggest:"              # a kind of suggestion: its switch is the one in Suggestions
BACK = "Overview's days, weeks, months and years"
LOOKS = "Your Day, Your Week, Your Month and the journal"
WRAPPED = "Your Year and Your YEAR"
GREW = "This Day"


class Off(LookupError):
    """You turned it off."""

    def __init__(self, name="This"):
        super().__init__(f"{name} is turned off in Metrics.")


@dataclass(frozen=True)
class Metric:
    id: str
    name: str
    group: str
    about: str
    reads: tuple          # apps, by the names you know them by
    shows: tuple
    stored: tuple = ()    # ((the file in data/, what of it and for how long), …)
    ai: tuple = ()        # what a key needs to ask for it (mcp/registry.py); () for never
    parts: tuple = ()     # of lookback.py, year.py and years.py
    needs: tuple = ()     # metrics it's made from: with one of them off it's off
    again: str = "It's worked out again at once, for all the days there are."  # when you turn it on again


GROUPS = {
    "days": ("What you did", "Counted from your own apps when you open a page that shows it."),
    "played": ("Listened and watched", "What played, and for how long."),
    "places": ("Where you were", "From your phone and your photos."),
    "people": ("People", "Who you were with, and how much you were in touch."),
    "mood": ("Mood, and what goes with it", "How you were, and on which days."),
    "machine": ("Time, home and machine", "What adlerOS counts while you use it, and what your devices did."),
    "suggest": ("Suggestions", "The same switches as on the page Suggestions."),
}
LOST = "The days in between are lost, since nothing else remembers them."

ALL = {m.id: m for m in (
    Metric("events", "Events", "days", "How many events you had, which days were busiest, who was invited, and what all is linked to one subject.",
           ("Calendar", "Contacts", "Mail (only your own addresses)", "Links"), (LOOKS, WRAPPED, GREW, "Trips"), ai=("calendar",), parts=("events",)),
    Metric("finished", "Things you finished", "days", "The tasks you finished and the lines you ticked off in your notes, by the day.",
           ("Tasks", "Notes"), (LOOKS, WRAPPED, GREW, "Trips"), ai=("tasks", "notes"), parts=("tasks", "notes", "finished")),
    Metric("photos", "Photos", "days", "How many photos and videos you took, when, and in which towns.",
           ("Gallery",), (LOOKS, WRAPPED, GREW, "Trips"), ai=("photos",), parts=("photos",)),
    Metric("journal", "Journal in numbers", "days", "How often and how much you wrote, your days in a row, and your tags.",
           ("Journal",), (LOOKS, WRAPPED, GREW, "Journal, In numbers"), ai=("journal",), parts=("journal", "words")),
    Metric("note-numbers", "Notes in numbers", "days", "How many notes and words you have, and the sums of what your Bases track. It's added up in your browser.",
           ("Notes",), ("Luna, In numbers", "Your YEAR")),
    Metric("mail", "Mail", "days", "How many emails you wrote and got, and who you wrote to most.",
           ("Mail",), (LOOKS, WRAPPED, GREW), ai=("mail",), parts=("mail",)),
    Metric("news", "News", "days", "How many articles you read, and from which sites.",
           ("News",), (LOOKS, WRAPPED, GREW), ai=("news",), parts=("news",)),
    Metric("books", "Books", "days", "The books you finished.",
           ("Books",), (LOOKS, WRAPPED, GREW), ai=("media",), parts=("books",)),
    Metric("documents", "Documents", "days", "How many papers came in, and from whom.",
           ("Documents",), (LOOKS, WRAPPED, GREW), ai=("documents",), parts=("documents",)),
    Metric("memos", "Voice memos", "days", "How many voice memos you made.",
           ("Voice Memos",), (LOOKS, WRAPPED, GREW), ai=("files",), parts=("memos",)),
    Metric("recipes", "Cooking", "days", "What you cooked and planned, and how often.",
           ("Recipes",), (LOOKS, WRAPPED, GREW), ai=("recipes",), parts=("recipes",)),
    Metric("code", "Code", "days", "Your commits, and your issues and pull requests, by the day and the repository.",
           ("Code",), (LOOKS, WRAPPED, GREW), ai=("code",), parts=("code", "commits")),
    Metric("trips", "Trips", "days", "How many trips you made and how many days you were away, and times that look like a trip and aren't marked. The trips themselves are yours and stay.",
           ("Trips", "Places", "Gallery"), (LOOKS, WRAPPED, GREW, "Trips, Were these trips?"), ai=("you",), parts=("trips",)),

    Metric("music", "Music", "played", "Which songs, artists and albums you heard, how often and for how long.",
           ("Music", "Navidrome's own log of what was played in any of its apps"), (LOOKS, WRAPPED, GREW, "Your Time", "Side by side"),
           stored=(("time.db", "Each song that played in adlerOS with its name, when and for how long, and the minutes from each playlist. Until you clear it."),), ai=("you",), parts=("music",),
           again=f"What Navidrome logged is there again at once. What only adlerOS counted isn't: {LOST[0].lower()}{LOST[1:]}"),
    Metric("play-counts", "Play counts in Music", "played", "How often you played each song, and what you played last.",
           ("Music", "Navidrome's play counts"), ("Music: Home, Most played and the stations made from what you play",),
           stored=(("music-plays.json", "For each song how often and when last, the last 300 songs and the last 50 albums, playlists and stations. Until you delete it."),),
           again="It counts on from what's kept. Plays in between count only if Navidrome counted them."),
    Metric("heard", "Podcasts, radio, audiobooks and videos", "played", "What you heard and watched besides songs and Live TV, and for how long.",
           ("Podcasts", "Books", "Radio", "Videos"), (LOOKS, WRAPPED, GREW, "Your Time"),
           stored=(("time.db", "Each one that played in adlerOS with its name, when and for how long. Until you clear it."),), ai=("you",), parts=("heard",), again=LOST),
    Metric("videos", "Films and series", "played", "The films and episodes you watched to the end, from Jellyfin.",
           ("Videos",), (LOOKS, WRAPPED, GREW), ai=("media",), parts=("videos",)),
    Metric("tv", "Live TV", "played", "Which channels you watched, and for how long.",
           ("Live TV",), (LOOKS, WRAPPED, GREW), stored=(("time.db", "Each channel you watched, when and for how long. Until you clear it."),), ai=("you",), parts=("tv",), again=LOST),

    Metric("places", "Places", "places", "Where you were, when, how long and how often, made from the points your phone sends.",
           ("Dawarich", "Gallery (to name a town)", "Calendar (what was on while you were there)"), ("Places", LOOKS, WRAPPED, GREW, "Your Time", "Trips", "Suggestions", "Side by side"),
           stored=(("places.db", "Every point your phone sent, every stay, and the names you gave your places. Until you delete it."),), ai=("you",), parts=("places",),
           again="Everything Dawarich still has is read again, the days in between too."),
    Metric("photo-places", "Where your photos were taken", "places", "The time, spot and town of every photo, for days your phone sent nothing.",
           ("Gallery",), ("Places", "Trips", "Suggestions"), stored=(("places.db", "For each photo its id, time, spot and town. All of it is read anew once a week, and it stays until you delete it."),), ai=("you",),
           again="All your photos are read again within an hour."),

    Metric("people", "Who you were with", "people", "On which days you were with whom, by photos, events, calls and what you wrote down.",
           ("Gallery", "Calendar", "Phone", "Contacts", "Monica", "Mail (only your own name)", "Trips"), (LOOKS, WRAPPED, GREW, "A person's page, Over the years"), ai=("contacts",), parts=("people",)),
    Metric("together", "You and them", "people", "The last mails, events and photos with a person, how many there were, and when you were last in touch.",
           ("Mail", "Calendar", "Gallery", "Chats (only when)"), ("A person's page",), ai=("contacts",)),
    Metric("calls", "Calls", "people", "How many calls you had and with whom: the ones you made in Phone and the ones you wrote down.",
           ("Phone", "Monica", "Contacts"), (LOOKS, WRAPPED, GREW, "A person's page", "Suggestions", "Side by side"),
           stored=(("calls.db", "Each call made in Phone with its number, name and time. Phone itself forgets all but the last hundred, here they stay until you remove them."),), ai=("contacts",), parts=("calls",),
           again="The calls Phone still has in its Recents are taken in, the last hundred at most. Older ones from in between are lost."),
    Metric("texts", "Messages a day", "people", "How many messages you and others wrote in each chat on each day. Counted without keeping a word of them.",
           ("Chats, the old ones you brought in too", "Contacts"), (LOOKS, "A person's page, Over the years", "Suggestions", "Side by side", "Mood next to texting"),
           stored=(("chats.db", "For each chat and day who wrote and how many messages. Until you delete it or log in as somebody else."),),
           again="The messages from in between are read back from Synapse and counted, so no day is missing."),
    Metric("waiting", "Who's waiting for your answer", "people", "In which chats the last word is somebody else's, and since when.",
           ("Chats", "Contacts"), ("Your Day", "A notification in the evening, if you turned that on in Chats"),
           stored=(("chats.db", "For each chat when you and when they last wrote. Messages a day uses the same times, so they're only kept while one of the two is on."),),
           again="It's there again at once. An answer you gave somebody in another app while Messages a day was off too may be missed."),

    Metric("mood", "Mood", "mood", "The averages of your mood and the sums of what else you track, by day, month and year. Your entries are yours and stay in Mood.",
           ("Mood",), (LOOKS, WRAPPED, GREW), ai=("you",), parts=("mood",)),
    Metric("mood-tells", "What goes together in Mood", "mood", "Your mood on days with something you track against days without. It's worked out in your browser from four days on each side, so it can be chance.",
           ("Mood",), ("Mood, Numbers",), needs=("mood",)),
    Metric("mood-texting", "Mood next to texting", "mood", "How you were on days you texted more than usual, with everybody or with one person, and on the other days.",
           ("Mood", "Chats", "Contacts"), ("This page", "Side by side"), needs=("mood", "texts")),
    Metric("mood-places", "Mood at your places", "mood", "How you were on days at the places you go to most, and on the other days.",
           ("Mood", "Places"), ("Places, How your days there were",), needs=("mood", "places")),
    Metric("alarm-sleep", "Your alarm and your sleep", "mood", "How long you slept on days an alarm rang, and on the other days.",
           ("Clock", "Mood"), ("Clock, in an alarm",), stored=(("later.db", "For each day when an alarm rang. Two years of it, or until you delete it."),), needs=("mood",),
           again=f"It counts from then on. {LOST}"),
    Metric("heard-ways", "What you hear on your ways", "played", "What played in adlerOS on the ways you take most, between two of your places.",
           ("Places", "Your Time"), ("Places, What you listen to on your ways",), needs=("places",)),
    Metric(f"{KIND}pattern", "", "mood", "", (), ("Suggestions, Side by side",), needs=("mood",), again="It's worked out again in the background, within half an hour."),

    Metric("time", "Your Time", "machine", "How long each app is in front of you, by the hour, how often you open it, and what stands out in a week, like late evenings.",
           ("adlerOS itself",), ("Your Time", LOOKS, WRAPPED, GREW, "The limits you set"),
           stored=(("time.db", "For each hour, app and kind of device the seconds and how often it was opened. Until you clear it."),), ai=("you",), parts=("time",),
           again=f"It counts from then on. {LOST} What plays isn't counted either while this is off, since the page tells both at once."),
    Metric("calculator", "Calculator", "machine", "What you worked out, and how often.",
           ("Calculator",), (LOOKS, WRAPPED, GREW), stored=(("calculator.db", "Each calculation with its result and time. Until you clear it."),), ai=("you",), parts=("calculator",), again=LOST),
    Metric("home", "Your home", "machine", "How often and how long lights, switches, doors and the like were on or open.",
           ("Home",), (LOOKS, WRAPPED, GREW), stored=(("house.db", "For each device and day how often and how long. Until you delete it."),), ai=("home",), parts=("home",),
           again="Home Assistant remembers about ten days, and those are counted again. Older ones from in between are lost."),
    Metric("torrents", "Torrents", "machine", "How many downloads were done on which day, and how big they were.",
           ("Torrents",), (LOOKS, WRAPPED, GREW), stored=(("counts.db", "For each download when it was done, how big it is and how much was shared, without its name. Until you delete it."),), ai=("torrents",), parts=("torrents",),
           again="What's still in qBittorrent is counted again. What was taken out in between is lost."),
    Metric("synced", "Files synced", "machine", "How many files changed on which day, by folder and device.",
           ("Sync",), (LOOKS, WRAPPED, GREW), stored=(("counts.db", "For each day, folder and device how many files, without their names. Until you delete it."),), ai=("sync",), parts=("synced",),
           again="Syncthing remembers its last thousand changes since it started, and those are counted again. Older ones from in between are lost."),
)}
PARTS = {part: m.id for m in ALL.values() for part in m.parts}


def every():
    """{id: Metric}, with the kinds of suggestions as they say it themselves."""
    from features import suggest  # here, since those ask for their switch in this file
    out = dict(ALL)
    for k in suggest.KINDS.values():
        was = ALL.get(KIND + k.id)
        out[KIND + k.id] = Metric(KIND + k.id, k.name, was.group if was else "suggest", f"{k.about}.", tuple(suggest.app_name(a) for a in k.reads), was.shows if was else ("Suggestions",) if k.page_only else ("Suggestions", "Your Day", *([suggest.app_name(k.app)] if k.in_app else [])),
                                  stored=(("suggestions.db", "On which days one was shown and which you said no to, without its words. The days go after a month, and what you said no to stays until you take it back."),), needs=was.needs if was else (), again="It's looked for again in the background, within half an hour.")
    return out


# ------------------------------------------------------------ the switches

def off():
    """The ids you turned off, of those whose switch is kept here. With a file
    that can't be read all of them are, since one of them may be one you
    turned off."""
    try:
        return {str(i) for i in json.loads(FILE.read_text())["off"]}
    except FileNotFoundError:
        return set()
    except (OSError, ValueError, KeyError, TypeError):
        return {i for i in ALL if i != "time" and not i.startswith(KIND)}


def keep(ids):
    write_private(FILE, json.dumps({"off": sorted(ids)}))


def switch(which):
    """Its own switch, whatever it's made from."""
    if which == "time":
        from features.time_spent import prefs
        return prefs()["on"]
    if which.startswith(KIND):
        from features import suggest_kept
        return which.removeprefix(KIND) not in suggest_kept.off()
    return which not in off()


def on(which):
    return switch(which) and all(on(x) for x in (ALL[which].needs if which in ALL else ()))


def need(which):
    if not on(which):
        raise Off(ALL[which].name)


def part_on(part, looking=False):
    """Whether a part is worked out. Looking back on some days shows songs
    and the rest that played as one, so that's there with either."""
    return on(PARTS[part]) or looking and part == "heard" and on("music")


def need_part(part, looking=False):
    if not part_on(part, looking):
        raise Off(ALL[PARTS[part]].name)
