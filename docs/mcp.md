# AI (MCP)

← [README](../README.md)

adlerOS is an [MCP](https://modelcontextprotocol.io) server, so an AI app can use your
calendar, notes, tasks, mail and the rest, and the links between them. It's made with a
model on your own computer in mind (LM Studio, Open WebUI, an agent of your own), and any app
that speaks MCP works. Until you make a key, it lets nobody in.

## Connect one

1. In adlerOS, open Settings, Connections, **AI (MCP)** and press **New key**. It needs admin
   mode, since a key opens your apps to whoever has it.
2. Name it and pick what it may see. Torrents, Mail, Journal, and Your Time and places aren't ticked to
   begin with. Without **It may change things too**, it only looks.
3. Copy the settings it shows into your AI app. The key is shown that once.

Most apps take this:

```json
{
  "mcpServers": {
    "adleros": {
      "type": "http",
      "url": "http://<your adlerOS>:8686/mcp",
      "headers": { "Authorization": "Bearer adl_…" }
    }
  }
}
```

An app that can only start a program on your computer uses
[`mcp/adleros-mcp.py`](../mcp/adleros-mcp.py), one file that needs Python and nothing else:

```json
{
  "mcpServers": {
    "adleros": {
      "command": "python3",
      "args": ["/path/to/adleros-mcp.py"],
      "env": { "ADLEROS_MCP_URL": "http://<your adlerOS>:8686/mcp", "ADLEROS_MCP_KEY": "adl_…" }
    }
  }
}
```

The AI app has to be able to reach adlerOS. If you set `ADLEROS_NETWORKS`, its address has to
be in there, also when it runs in a container on the same machine.

## One address for each app

A small model gets lost among many tools. `/mcp` has all of them, and each app has an address
with only its own, like `/mcp/calendar` or `/mcp/notes`. The same key works for all of them.

| Address | Looks | Changes |
|---|---|---|
| `/mcp/calendar` | `calendar_events`, `calendar_free_time`, `calendar_get_ready` | `calendar_add`, `calendar_change`, `calendar_plan_task` |
| `/mcp/tasks` | `tasks_list`, `tasks_search` | `tasks_add`, `tasks_change` |
| `/mcp/contacts` | `contacts_search`, `contacts_person`, `contacts_birthdays` | `contacts_add` |
| `/mcp/notes` | `notes_search`, `notes_list`, `notes_read` | `notes_new`, `notes_append` |
| `/mcp/links` | `links_of` | `links_add`, `links_remove` |
| `/mcp/files` | `files_list`, `files_search`, `files_read` | `files_new` |
| `/mcp/documents` | `documents_search`, `documents_read` | |
| `/mcp/news` | `news_articles`, `news_read` | `news_mark`, `news_follow` |
| `/mcp/photos` | `photos_search`, `photos_look` | |
| `/mcp/music` | `music_search`, `music_playlists` | `music_make_playlist` |
| `/mcp/media` | `media_going_on`, `media_search` | |
| `/mcp/tv` | `tv_on_now`, `tv_guide_search`, `tv_recordings` | `tv_record` |
| `/mcp/home` | `home_devices` | `home_do` |
| `/mcp/clock` | `clock_alarms` | `clock_add_alarm` |
| `/mcp/recipes` | `recipes_search`, `recipes_read`, `recipes_plan` | `recipes_plan_add`, `recipes_buy` |
| `/mcp/web` | `web_search` | |
| `/mcp/code` | `code_repositories`, `code_read`, `code_commits`, `code_issues`, `code_lately` | `code_new_issue`, `code_comment` |
| `/mcp/torrents` | `torrents_list`, `torrents_read` | `torrents_add`, `torrents_pause`, `torrents_resume` |
| `/mcp/sync` | `sync_status`, `sync_folder`, `sync_changes`, `sync_conflicts` | `sync_rescan`, `sync_pause` |
| `/mcp/machine` | `machine_status`, `machine_apps`, `machine_notifications` | |
| `/mcp/mail` | `mail_list`, `mail_search`, `mail_read` | `mail_draft`, `mail_mark` |
| `/mcp/journal` | `journal_entries`, `journal_search` | |
| `/mcp/you` | `you_time`, `you_look_back`, `you_places`, `you_trips`, `you_mood`, `you_year`, `you_growth` | `you_trip_mark` |
| `/mcp` | all of these, `today` and `search_everything` | all of these |

`/mcp` also has five prompts to begin with (Plan my day, Weekly review, Get ready for
something, Catch up on mail, Connect the dots), and things to attach to a chat, like today, the
open tasks, or a note by its path.

## What it can't do

- Send a mail. It writes drafts, and you send them.
- Delete anything, or write over a note or file that's there. A link can be taken away, and the
  two things it joined stay.
- Open a lock, a garage or a front door, or touch an alarm system.
- Read hidden files, files named like a secret (`.env`, keys, passwords), Root, or a locked
  part of the journal. The journal is closed to the notes and files tools too.
- Settle a sync conflict, or add, share or remove a folder or device in Syncthing.
- Use the terminal, admin mode, maintenance, or your settings.

Settings lists what was changed with your keys, and a key you remove stops working at once.

## Worth knowing

- A model that runs elsewhere sends what it reads to whoever runs it. Give its key only what
  you'd send them.
- Mails, articles and files are other people's words, and some are written to make an AI do
  something. The tools tell the model so, which helps and isn't a guarantee. A key that only
  looks can't do any harm in adlerOS itself, but an AI app with other tools could still pass on
  what it read. Let your AI app ask you before it uses a tool that changes or sends something.
- adlerOS speaks MCP 2026-07-28, and the versions from 2024-11-05 to 2025-11-25 for apps that
  aren't there yet. Each request stands alone, and no session is kept.
