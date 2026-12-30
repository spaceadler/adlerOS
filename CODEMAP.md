# Codemap: adleros

← [README](README.md)

> Generated from commit `01979fc` by `scripts/codemap.py`. Regenerate it from the workspace root with `python3 scripts/codemap.py adleros`; don't edit it by hand.

## Files

Each box is a source file and its function count; an arrow means calls into that file.

```mermaid
flowchart LR
    n_app_static_bigui_js["app/static/bigui.js · 98"]
    n_app_static_windows_js["app/static/windows.js · 97"]
    n_app_static_files_js["app/static/files.js · 92"]
    n_app_static_books_js["app/static/books.js · 79"]
    n_app_static_podcasts_js["app/static/podcasts.js · 78"]
    n_app_static_calendar_js["app/static/calendar.js · 74"]
    n_app_static_gallery_js["app/static/gallery.js · 74"]
    n_agent_apps_py["agent/apps.py · 74"]
    n_app_static_calculator_window_js["app/static/calculator/window.js · 67"]
    n_app_features_mail_py["app/features/mail.py · 65"]
    n_app_static_terminal_js["app/static/terminal.js · 64"]
    n_app_features_news_local_py["app/features/news_local.py · 64"]
    n_app_static_mail_js["app/static/mail.js · 64"]
    n_app_static_settings_js["app/static/settings.js · 57"]
    n_app_static_desk_js["app/static/desk.js · 55"]
    n_app_static_tasks_js["app/static/tasks.js · 53"]
    n_app_static_journal_js["app/static/journal.js · 46"]
    n_app_static_news_js["app/static/news.js · 46"]
    n_app_static_documents_js["app/static/documents.js · 45"]
    n_app_static_store_js["app/static/store.js · 43"]
    n_app_static_clock_js["app/static/clock.js · 42"]
    n_app_static_voicememos_js["app/static/voicememos.js · 40"]
    n_app_static_menubar_js["app/static/menubar.js · 38"]
    n_app_ical_py["app/ical.py · 38"]
    n_app_features_alerts_py["app/features/alerts.py · 37"]
    n_app_features_alerts_py -->|2| n_app_features_mail_py
    n_app_features_alerts_py -->|1| n_app_ical_py
```

(203 smaller files not drawn.)

## Hubs

The most connected functions: where a change reaches furthest.

| Function | Where | Called by | Calls |
|---|---|---|---|
| `locate()` | `app/features/files.py:81` | 57 | 2 |
| `write_private()` | `app/core/util.py:13` | 56 | 0 |
| `get()` | `app/mcp/ask.py:66` | 42 | 1 |
| `install_setting()` | `app/core/settings.py:50` | 37 | 1 |
| `calendar_write()` | `app/features/calendar.py:177` | 1 | 30 |
| `Failed` | `app/mcp/ask.py:13` | 30 | 0 |
| `MailError` | `app/features/mail.py:49` | 29 | 0 |
| `load_settings()` | `app/core/settings.py:18` | 29 | 0 |
| `installed_apps()` | `app/features/apps.py:83` | 24 | 3 |
| `short()` | `app/mcp/shared.py:48` | 26 | 0 |
| `tkShow()` | `app/static/tasks.js:197` | 19 | 7 |
| `ask()` | `app/features/news_local.py:587` | 1 | 24 |
| `good()` | `app/features/mail.py:305` | 24 | 1 |
| `choose()` | `app/features/mail.py:313` | 22 | 2 |
| `place_path()` | `app/features/files.py:103` | 23 | 0 |

```mermaid
flowchart LR
    n_app_features_files_locate["locate()"]
    n_app_core_util_write_private["write_private()"]
    n_app_mcp_ask_get["get()"]
    n_app_core_settings_install_setting["install_setting()"]
    n_app_features_calendar_calendar_write["calendar_write()"]
    n_app_mcp_ask_failed["Failed"]
    n_app_features_mail_mailerror["MailError"]
    n_app_core_settings_load_settings["load_settings()"]
    n_app_features_apps_installed_apps["installed_apps()"]
    n_app_mcp_shared_short["short()"]
    n_app_static_tasks_tkshow["tkShow()"]
    n_app_features_news_local_ask["ask()"]
    n_app_features_mail_good["good()"]
    n_app_features_mail_choose["choose()"]
    n_app_features_files_place_path["place_path()"]
    n_app_features_mail_good --> n_app_features_mail_mailerror
    n_app_features_mail_choose --> n_app_features_mail_mailerror
```

## Functions

### `agent/agent.py`

- `stamp()` L63
- `log()` L67
- `write_private()` L73
- `rewrite()` L82
- `new_log()` L92
- `save_job()` L100 → `write_private()`
- `prune_jobs()` L104
- `read_request()` L113
- `load_actions()` L130
- `validate_params()` L142
- `set_config()` L170 → `settings_lines()`, `rewrite()`
- `expand()` L187
- `run()` L203 → `save_job()`
- `run_for_result()` L228
- `process()` L247 → `read_request()`, `log()`, `stamp()`, `validate_params()`, `save_job()`, `new_log()`, `set_config()`, `expand()`, `run_for_result()`, `run()`
- `main()` L322 → `own_folder()`, `load_actions()`, `process()`, `prune_jobs()`

### `agent/apps.py`

- `say()` L113
- `rewrite()` L117
- `compose_file()` L138
- `folder_compose_files()` L150 → `compose_file()`
- `setting()` L167 → `read_env()`
- `catalog()` L171
- `registry_app()` L187
- `registry_apps()` L205 → `registry_app()`
- `catalog_app()` L231 → `folder_compose_files()`
- `every_app()` L237 → `read_env()`, `catalog()`, `catalog_app()`, `registry_apps()`, `store_templates()`
- `all_apps()` L258 → `every_app()`
- `docker_env()` L265
- `compose()` L271 → `untrusted()`, `say()`, `docker_env()`
- `run_installer()` L282 → `say()`, `docker_env()`
- `containers()` L290 → `docker_env()`
- `app_status()` L321 → `containers()`, `summarize()`
- `usage()` L348 → `docker_env()`, `app_status()`, `parse_bytes()`
- `scoped()` L385
- `pre_start()` L390 → `untrusted()`, `say()`, `docker_env()`, `read_env()`
- `start()` L404 → `pre_start()`, `say()`, `compose()`, `first_failure()`, `scoped()`
- `stop()` L415 → `compose()`, `first_failure()`, `scoped()`
- `restart()` L419 → `app_status()`, `say()`, `start()`, `compose()`, `first_failure()`, `scoped()`
- `update()` L426 → `compose()`, `first_failure()`, `scoped()`, `say()`, `start()`
- `logs()` L435 → `scoped()`, `docker_env()`
- `remove_containers()` L453 → `compose()`, `first_failure()`, `scoped()`
- `set_chosen()` L460 → `read_env()`, `catalog()`, `settings_lines()`, `rewrite()`
- `set_setting()` L476 → `settings_lines()`, `rewrite()`
- `set_roots()` L491 → `untrusted()`, `set_setting()`, `say()`
- `write_record()` L511 → `write_private()`
- `set_registry_installed()` L518 → `write_record()`
- `delete()` L522 → `remove_containers()`, `say()`, `forget()`, `set_registry_installed()`, `set_chosen()`, `run_installer()`
- `install()` L540 → `set_registry_installed()`, `start()`, `store_install()`, `set_chosen()`, `say()`, `run_installer()`
- `image_path()` L555
- `known_apps()` L565
- `classify()` L583 → `image_path()`, `known_apps()`
- `backing()` L595
- `host_address()` L611 → `setting()`
- `new_app_id()` L633 → `slug()`, `catalog()`
- `store_install()` L689 → `apps_dir()`, `registry_apps()`, `free_port()`, `setting()`, `render_env()`, `rewrite()`, `make_mount_dirs()`, `say()`, `host_address()`, `compose()`, +1
- `plan_file()` L731 → `classify()`, `backing()`
- `record_for()` L773 → `backing()`, `web_port()`, `image_path()`, `new_app_id()`, `host_address()`
- `discover()` L799 → `setting()`, `say()`, `every_app()`, `known_apps()`, `web_writable()`, `find_compose_files()`, `services()`, `plan_file()`, `record_for()`, `write_record()`, +1
- `proxy_hosts()` L844 → `host_address()`, `registry_apps()`
- `use_proxy_addresses()` L871 → `proxy_hosts()`, `registry_apps()`, `host_address()`, `services()`, `write_record()`, `say()`
- `first_failure()` L904
- `web_writable()` L928 → `mounted()`, `setting()`
- `untrusted()` L940 → `web_writable()`
- `importable()` L945 → `untrusted()`
- `services()` L959 → `docker_env()`
- `find_compose_files()` L993 → `compose_file()`
- `scan()` L1012 → `every_app()`, `find_compose_files()`, `importable()`, `taken_services()`, `services()`
- `import_app()` L1050 → `importable()`, `services()`, `every_app()`, `taken_services()`, `new_app_id()`, `classify()`, `write_record()`, `say()`
- `add_site()` L1096 → `every_app()`, `new_app_id()`, `write_record()`, `say()`
- `forget()` L1126 → `registry_app()`, `say()`
- `set_url()` L1140 → `registry_app()`, `host_address()`, `say()`, `write_record()`
- `firefox_container()` L1164 → `docker_env()`
- `firefox_prefs()` L1200 → `rewrite()`
- `firefox_quit()` L1220 → `registry_apps()`, `firefox_container()`, `firefox_prefs()`, `docker_env()`
- `firefox_url()` L1234 → `registry_apps()`, `firefox_container()`, `firefox_prefs()`, `docker_env()`
- `main()` L1277 → `firefox_url()`, `firefox_quit()`, `discover()`, `scan()`, `set_roots()`, `import_app()`, `add_site()`, `forget()`, `set_url()`, `all_apps()`, +4
- … and 14 less-connected functions

### `agent/connect.py`

- `say()` L42
- `set_setting()` L46 → `settings_lines()`
- `Install` L69
- `.__init__()` L73 → `read_env()`, `.registry()`
- `.registry()` L102
- `.env()` L112 → `read_env()`
- `.url()` L115 → `.env()`
- `.folder()` L122
- `call()` L128
- `said()` L145
- `wait_for()` L156 → `say()`
- `Terminal` L175
- `.__init__()` L178
- `.ask()` L186
- `.yes()` L194 → `.ask()`
- `.password()` L197
- `.new_password()` L200 → `.password()`, `say()`
- `paperless()` L213 → `read_env()`, `call()`, `wait_for()`, `set_setting()`, `said()`, `say()`
- `immich()` L240 → `call()`, `wait_for()`, `said()`, `say()`, `set_setting()`
- `subsonic_ok()` L284 → `call()`
- `navidrome()` L292 → `call()`, `wait_for()`, `say()`, `said()`, `subsonic_ok()`, `set_setting()`
- `main()` L334 → `Install`, `Terminal`, `say()`

### `agent/files.py`

- `setting()` L37 → `read_env()`
- `folder()` L41
- `places()` L46 → `folder()`, `setting()`
- `Refused` L57
- `locate()` L61 → `Refused`
- `files_path()` L89
- `good_name()` L94
- `changeable()` L99 → `Refused`
- `unique_name()` L105
- `move()` L114
- `copy()` L127
- `op_text()` L136 → `locate()`, `changeable()`, `Refused`, `files_path()`
- `op_mkdir()` L158 → `locate()`, `good_name()`, `Refused`, `files_path()`
- `op_rename()` L169 → `locate()`, `changeable()`, `good_name()`, `Refused`, `files_path()`
- `op_delete()` L181 → `Refused`, `locate()`, `changeable()`, `files_path()`, `move()`
- `op_restore()` L195 → `locate()`, `move()`, `unique_name()`
- `op_transfer()` L218 → `locate()`, `Refused`, `changeable()`, `unique_name()`, `copy()`, `move()`, `files_path()`
- `read_request()` L238 → `Refused`, `own_folder()`
- `main()` L258 → `read_request()`, `terminal_on()`, `Refused`, `places()`

### `agent/maint`

- `run()` L9

### `agent/shared.py`

- `own_folder()` L7
- `settings_lines()` L25
- `read_env()` L33 → `settings_lines()`
- `terminal_on()` L54 → `read_env()`

### `agent/tailscale.py`

- `ts()` L24
- `status()` L28 → `ts()`
- `host_path()` L46 → `places()`, `locate()`
- `open_inbox()` L58
- `get()` L73 → `places()`, `get_into()`, `open_inbox()`
- `get_into()` L93 → `move()`, `unique_name()`, `host_path()`, `ts()`
- `send()` L118 → `host_path()`, `ts()`

### `agent/terminal.py`

- `log()` L66
- `login_shell()` L70
- `start_folder()` L83 → `read_env()`
- `ours()` L92
- `write_ended()` L101
- `read_small()` L108
- `set_size()` L114
- `message()` L120
- `bind_here()` L124
- `Window` L137
- `.__init__()` L140
- `.messages()` L145
- `Session` L158
- `.__init__()` L159 → `bind_here()`, `login_shell()`, `start_folder()`, `set_size()`, `log()`
- `.read_shell()` L199 → `message()`, `.send()`
- `.write_shell()` L221
- `.send()` L230 → `log()`, `.drop()`
- `.accept()` L236 → `Window`, `message()`, `.send()`, `.redraw()`
- `.redraw()` L255
- `.read_window()` L263 → `.drop()`, `.resize()`, `log()`
- `.write_window()` L287 → `.drop()`
- `.drop()` L296
- `.resize()` L300 → `set_size()`
- `.wanted_closed()` L310
- `.end()` L313 → `write_ended()`, `message()`, `.drop()`, `log()`
- `new_requests()` L357 → `ours()`, `read_small()`, `refuse()`
- `refuse()` L383 → `log()`, `write_ended()`
- `tidy()` L394 → `ours()`
- `main()` L412 → `own_folder()`, `terminal_on()`, `new_requests()`, `refuse()`, `Session`, `tidy()`

### `app/core/auth.py`

- `_going()` L24
- `admin_until()` L31 → `_going()`
- `admin_left()` L38 → `admin_until()`
- `admin_on()` L44 → `admin_until()`
- `admin_switch()` L54 → `_going()`
- `admin_only_for()` L68
- `hash_password()` L76
- `password_ok()` L82 → `load_settings()`
- `_load_logins()` L104
- `_save_logins()` L118 → `_going()`, `write_private()`
- `_sign()` L130 → `load_settings()`
- `new_session()` L138 → `_save_logins()`, `_sign()`
- `open_lately()` L149 → `_going()`
- `session_id()` L156 → `_sign()`, `_going()`, `_save_logins()`
- `revoke()` L179 → `session_id()`, `_save_logins()`
- `try_password()` L190 → `password_ok()`
- `forget_failures()` L209

### `app/core/jobs.py`

- `load_actions()` L16
- `needs_admin()` L31 → `installed_apps()`
- `action_summary()` L40
- `validate_action()` L49
- `read_job()` L74
- `recent_jobs()` L84 → `read_job()`
- `unfinished_jobs()` L97 → `read_job()`
- `busy_job()` L110 → `unfinished_jobs()`
- `queue_action()` L122 → `unfinished_jobs()`, `busy_job()`, `stamp()`, `write_private()`

### `app/core/settings.py`

- `load_settings()` L18
- `save_settings()` L26 → `load_settings()`, `write_private()`
- `display_name()` L33 → `load_settings()`
- `search_url()` L37 → `load_settings()`, `installed_apps()`
- `install_setting()` L50 → `read_env_file()`
- `local_address()` L56 → `install_setting()`
- `migrate_settings()` L67 → `load_settings()`, `write_private()`

### `app/core/util.py`

- `stamp()` L9
- `write_private()` L13
- `read_env_file()` L21

### `app/features/alerts.py`

- `alert_settings()` L47 → `load_settings()`, `note_settings()`
- `valid_alerts()` L56 → `valid_note_settings()`
- `zone()` L61 → `install_setting()`, `load_settings()`, `named_zone()`
- `now()` L66 → `zone()`
- `load()` L70
- `keep()` L78 → `load()`, `change()`, `write_private()`
- `once()` L89 → `keep()`
- `change()` L91
- `was_told()` L102 → `load()`
- `new_ones()` L106 → `keep()`
- `change()` L110
- `daytime()` L117
- `listed()` L121
- `moment()` L127
- `coming()` L134 → `zone()`, `read()`
- `soon_events()` L143 → `calendar_events()`, `coming()`
- `read()` L144 → `now()`, `zone()`, `calendar_events()`
- `check_calendar()` L150 → `caldav()`, `alert_settings()`, `now()`, `once()`, `notify()`, `zone()`
- `ready()` L156 → `load()`, `soon_events()`, `daytime()`, `moment()`
- `check_leave()` L186 → `caldav()`, `leave_by()`, `now()`, `soon_events()`, `moment()`, `was_told()`, `leave()`, `once()`, `zone()`, `notify()`
- `check_tasks()` L207 → `now()`, `tasks_read()`, `once()`, `notify()`, `daytime()`, `was_told()`, `coming()`, `moment()`, `zone()`, `listed()`
- `read()` L211 → `zone()`, `tasks_read()`
- `ready()` L214 → `load()`, `coming()`, `moment()`, `zone()`
- `check_mail()` L236 → `accounts()`, `load()`, `arrived()`, `keep()`, `ours()`, `listed()`, `notify()`
- `check_contacts()` L259 → `now()`, `carddav()`, `daytime()`, `was_told()`, `carddav_state()`, `once()`, `notify()`
- `check_podcasts()` L274 → `abs_conn()`, `abs_json()`, `new_ones()`, `listed()`, `notify()`
- `check_videos()` L290 → `jf_conn()`, `jf_json()`, `jf_user()`, `new_ones()`, `listed()`, `notify()`
- `standing()` L305 → `keep()`
- `change()` L307
- `check_news()` L315 → `news_on()`, `standing()`, `notify()`, `news_feeds()`
- `check_home()` L322 → `hass()`, `load()`, `ask()`, `notify()`, `low()`, `standing()`
- `low()` L342
- `check_documents()` L349 → `newest()`, `new_ones()`, `now()`, `deadlines()`, `notify()`
- `check_week()` L363 → `now()`, `once()`, `notify()`
- `check_year()` L370 → `now()`, `once()`, `notify()`
- `watch()` L394 → `alert_settings()`
- `start_alerts()` L409

### `app/features/apps.py`

- `read_catalog()` L12
- `registry_apps()` L30
- `store_apps()` L64
- `installed_apps()` L83 → `registry_apps()`, `read_env_file()`, `read_catalog()`
- `available_apps()` L118 → `read_env_file()`, `read_catalog()`, `registry_apps()`, `store_apps()`

### `app/features/audiobookshelf.py`

- `abs_conn()` L45 → `install_setting()`, `installed_apps()`
- `abs_open()` L59 → `abs_conn()`
- `abs_json()` L71 → `abs_open()`
- `abs_error()` L80
- `pods_text()` L95
- `abs_progress_map()` L107
- `abs_episode()` L116
- `abs_library()` L125 → `abs_json()`, `abs_episode()`, `abs_progress_map()`
- `abs_item()` L150 → `abs_json()`, `pods_text()`, `abs_episode()`
- `abs_play()` L179 → `abs_json()`
- `abs_sync()` L195 → `abs_json()`
- `abs_podcast_library()` L208 → `abs_json()`
- `abs_subscribe()` L216 → `abs_podcast_library()`, `abs_json()`
- `abs_feed_episodes()` L243 → `abs_json()`
- `abs_download()` L262 → `abs_feed_episodes()`, `abs_json()`

### `app/features/birthdays.py`

- `birthdays_on()` L30 → `load_settings()`
- `kept()` L34
- `wanted()` L42
- `item()` L62 → `escape()`, `put()`, `serialize()`
- `make_even()` L72 → `caldav()`, `carddav()`, `wanted()`, `carddav_state()`, `caldav_home()`, `is_birthdays()`, `caldav_calendars()`, `dav_raw()`, `caldav_events()`, `item()`
- `is_birthdays()` L107
- `birthdays_due()` L111 → `kept()`, `now()`, `birthdays_on()`
- `birthdays_look()` L117 → `birthdays_due()`, `now()`, `birthdays_on()`, `write_private()`, `kept()`, `make_even()`
- `birthdays_changed()` L128
- `birthdays_keeper()` L133 → `birthdays_look()`

### `app/features/books.py`

- `books_dir()` L40 → `install_setting()`, `places_on()`, `locate()`
- `book_path()` L48 → `book_abs_file()`, `books_dir()`
- `book_key()` L64
- `book_names()` L70
- `person()` L89
- `books_state()` L102
- `books_list()` L110 → `books_dir()`, `books_state()`, `book_names()`, `epub_book()`, `book_key()`
- `books_save_state()` L137 → `books_state()`, `write_private()`
- `books_abs_items()` L159 → `abs_conn()`, `abs_json()`
- `books_abs_pending()` L218
- `books_abs_send()` L226 → `abs_json()`, `books_abs_pending()`, `write_private()`
- `books_abs_flush()` L247 → `books_abs_pending()`, `books_abs_send()`
- `books_abs_match()` L253
- `book_abs_file()` L270 → `books_abs_items()`, `abs_open()`

### `app/features/caldav.py`

- `caldav()` L40 → `caldav_server()`, `root()`
- `caldav_server()` L49 → `install_setting()`, `installed_apps()`
- `dav()` L60
- `dav_responses()` L84
- `dav_href()` L99
- `caldav_home()` L103 → `is_folder()`, `dav()`, `dav_responses()`, `dav_href()`
- `caldav_calendars()` L130 → `is_folder()`, `calendars()`, `dav()`, `dav_responses()`
- `caldav_events()` L160 → `is_folder()`, `items()`, `caldav_item()`, `dav()`, `dav_responses()`
- `caldav_item()` L182 → `parse()`, `events()`
- `calendar_state()` L190 → `caldav()`, `caldav_home()`, `caldav_calendars()`, `caldav_events()`
- `dav_raw()` L214 → `is_folder()`, `ask()`

### `app/features/calendar.py`

- `calendar_fields()` L20
- `cal_master()` L58 → `prop()`
- `cal_start()` L64 → `prop()`, `value_of()`
- `cal_wall()` L71
- `cal_aware()` L80
- `cal_encode()` L84 → `when_text()`, `put()`
- `cal_until_text()` L95
- `cal_rule()` L105 → `cal_until_text()`, `rrule_text()`
- `cal_stamp()` L117 → `put()`, `prop()`
- `cal_text()` L126 → `escape()`, `put()`, `remove()`
- `cal_zones_used()` L140 → `prop()`, `named_zone()`, `vtimezone()`
- `cal_shift()` L150
- `cal_times()` L156 → `remove()`, `cal_encode()`, `cal_wall()`
- `calendar_find()` L168
- `calendar_write()` L177 → `caldav()`, `calendar_state()`, `calendar_fields()`, `cal_times()`, `cal_text()`, `cal_rule()`, `add()`, `put()`, `cal_stamp()`, `cal_zones_used()`, +20
- `rid_of()` L246 → `prop()`, `value_of()`, `cal_wall()`
- `match()` L253 → `rid_of()`
- `send()` L256 → `dav_raw()`
- `first_start()` L260 → `cal_wall()`
- `cal_span()` L391 → `prop()`, `value_of()`, `duration()`
- `cal_split()` L399 → `prop()`, `events()`, `rrule()`, `starts()`, `put()`, `props()`, `values_of()`, `cal_wall()`, `remove()`, `add()`, +2
- `calendar_status()` L442 → `caldav()`, `is_folder()`, `caldav_server()`, `shown()`, `there()`, `calendar_state()`
- `calendar_events()` L464 → `named_zone()`, `calendar_state()`, `expand()`
- `calendar_find_uid()` L484 → `named_zone()`, `calendar_state()`, `expand()`
- `ends()` L498

### `app/features/car.py`

- `car_text()` L19
- `car_places_clean()` L23 → `car_text()`
- `car_places()` L42 → `car_places_clean()`
- `car_places_set()` L49 → `car_places_clean()`, `write_private()`

### `app/features/carddav.py`

- `carddav()` L46 → `carddav_server()`, `root()`, `there()`, `monica_conn()`
- `carddav_server()` L56 → `install_setting()`, `caldav_server()`
- `carddav_books()` L63 → `is_folder()`, `books()`, `dav()`, `dav_responses()`, `dav_href()`
- `vcard_lines()` L105
- `vcard_prop()` L115
- `vtext()` L137
- `vesc()` L141
- `vfold()` L145
- `vcard_props()` L158 → `vcard_lines()`, `vcard_prop()`
- `vcard_label()` L164 → `vtext()`
- `vcard_bday()` L179
- `card_id()` L188
- `card_info()` L192 → `vcard_props()`, `vtext()`, `card_id()`, `vcard_label()`, `vcard_bday()`
- `card_text()` L215 → `vcard_prop()`, `vcard_props()`, `vesc()`, `vtext()`, `vfold()`
- `carddav_items()` L268 → `dav()`, `dav_responses()`
- `carddav_state()` L283 → `carddav()`, `install_setting()`, `carddav_books()`, `carddav_items()`, `is_folder()`, `items()`, `card_info()`
- `carddav_status()` L309 → `carddav()`, `carddav_state()`, `is_folder()`, `carddav_server()`, `shown()`
- `card_by_id()` L329 → `carddav_state()`
- `card_public()` L334
- `contacts_links()` L339
- `contacts_link()` L347 → `contacts_links()`, `write_private()`
- `monica_for()` L356 → `monica_conn()`, `contacts_links()`, `monica_json()`, `contacts_link()`, `contact_fields_body()`
- `card_detail()` L382 → `card_by_id()`, `card_public()`, `monica_conn()`, `monica_for()`, `monica_json()`, `contacts_link()`, `monica_error()`
- `card_fields()` L404
- `card_write()` L429 → `carddav()`, `card_fields()`, `card_by_id()`, `dav_raw()`, `card_text()`, `contacts_links()`, `monica_conn()`, `monica_json()`, `contact_fields_body()`, `carddav_state()`, +2

### `app/features/clock.py`

- `standby_where()` L14
- `clock_get()` L47
- `clock_set()` L55 → `clock_get()`, `write_private()`

### `app/features/dates.py`

- `day_of()` L28
- `clock()` L48
- `find_dates()` L60 → `day_of()`, `clock()`

### `app/features/dav_folder.py`

- `shown()` L32 → `install_setting()`
- `root()` L38 → `shown()`, `locate()`, `places_on()`
- `there()` L43 → `root()`
- `is_folder()` L48
- `stop()` L52
- `quote()` L58
- `listed()` L62
- `read()` L70
- `write()` L76
- `key_of()` L89
- `uid_of()` L95 → `prop()`
- `events_apart()` L99 → `parse()`, `uid_of()`, `serialize()`
- `card_uid()` L113
- `cards_apart()` L119 → `card_uid()`
- `apart()` L123 → `read()`, `key_of()`
- `one_changed()` L133 → `read()`, `card_uid()`, `parse()`, `uid_of()`, `prop()`, `serialize()`
- `files_in()` L157 → `listed()`
- `tag()` L161
- `note()` L172
- `calendars()` L179 → `root()`, `quote()`, `note()`, `files_in()`, `tag()`
- `books()` L200 → `root()`, `listed()`, `tag()`
- `place_of()` L205 → `stop()`, `root()`
- `items()` L224 → `place_of()`, `files_in()`, `apart()`, `quote()`, `etag_of()`
- `etag_of()` L242
- `find()` L246 → `place_of()`, `stop()`, `apart()`
- `ask()` L267 → `answer()`, `stop()`
- `answer()` L277 → `place_of()`, `write()`, `listed()`, `find()`, `stop()`, `etag_of()`, `cards_apart()`, `events_apart()`, `one_changed()`

### `app/features/dawarich.py`

- `dawarich()` L17 → `install_setting()`, `installed_apps()`
- `dawarich_json()` L31 → `dawarich()`
- `dawarich_status()` L41 → `dawarich()`, `dawarich_json()`
- `dawarich_connect()` L55 → `dawarich_status()`, `dawarich_json()`, `write_private()`
- `last_seen()` L67 → `dawarich_json()`

### `app/features/deadlines.py`

- `deadlines()` L12 → `find_dates()`
- `document_deadlines()` L25 → `deadlines()`, `paperless_json()`
- `newest()` L29 → `paperless_json()`

### `app/features/device.py`

- `cpu_usage()` L28
- `beszel_conn()` L58 → `install_setting()`, `installed_apps()`
- `beszel_json()` L67
- `beszel_records()` L74 → `beszel_json()`
- `beszel_system()` L91 → `beszel_read()`, `beszel_conn()`
- `beszel_read()` L113 → `beszel_records()`, `install_setting()`
- `temp()` L127
- `mem()` L131
- `device_info()` L150 → `read_env_file()`, `cpu_usage()`, `beszel_system()`
- `backups_info()` L193

### `app/features/documents.py`

- `paperless()` L29 → `install_setting()`, `installed_apps()`
- `paperless_open()` L39 → `paperless()`
- `paperless_post_file()` L53 → `paperless_open()`
- `paperless_json()` L72 → `paperless_open()`
- `paperless_all()` L78 → `paperless_json()`
- `paperless_do()` L94 → `paperless_open()`
- `number()` L100
- `line()` L106
- `document_facts()` L113 → `line()`, `number()`
- `documents_change()` L135 → `documents_status()`, `document_facts()`, `number()`, `paperless_do()`, `line()`
- `documents_trash()` L153 → `paperless_json()`
- `documents_status()` L160 → `paperless()`, `paperless_json()`
- `documents_query()` L177

### `app/features/epub.py`

- `epub_book()` L27 → `epub_parse()`
- `epub_xml()` L44
- `epub_local()` L51
- `epub_parse()` L55 → `epub_xml()`, `epub_local()`
- `add()` L100
- `EpubClean` L126
- `.__init__()` L130
- `.handle_starttag()` L135 → `html_escape()`
- `.handle_startendtag()` L172 → `.handle_starttag()`
- `.handle_endtag()` L180
- `.handle_data()` L192 → `html_escape()`
- `.result()` L196
- `html_escape()` L200
- `epub_section()` L204 → `epub_book()`, `EpubClean`, `.result()`
- `epub_resource()` L219

### `app/features/files.py`

- `place_host()` L55
- `place_on()` L61 → `place_host()`
- `places_on()` L66 → `place_on()`
- `nested()` L70 → `place_host()`, `place_on()`
- `locate()` L81 → `place_on()`, `nested()`
- `place_path()` L103
- `is_top()` L108
- `is_kept()` L112 → `is_top()`
- `root_writes()` L124 → `admin_on()`, `terminal_enabled()`
- `good_name()` L130
- `file_kind()` L135
- `list_folder()` L144 → `nested()`, `file_kind()`
- `zip_members()` L178
- `unique_name()` L203
- `to_trash()` L213 → `place_path()`
- `trash_items()` L221 → `place_on()`
- `trash_slot()` L241 → `place_on()`
- `root_request()` L250 → `write_private()`, `load_actions()`, `queue_action()`

### `app/features/frames.py`

- `frame_headers()` L21 → `local_address()`
- `cert_trusted()` L47
- `frame_allowed()` L62
- `frame_patched()` L95 → `local_address()`
- `frame_answer()` L111 → `frame_headers()`, `frame_patched()`, `cert_trusted()`, `frame_allowed()`

### `app/features/gallery.py`

- `immich()` L30 → `install_setting()`, `installed_apps()`
- `immich_open()` L40 → `immich()`
- `immich_json()` L51 → `immich_open()`
- `gallery_query()` L56
- `gallery_status()` L79 → `immich()`, `install_setting()`, `immich_json()`
- `gallery_asset_lite()` L106

### `app/features/hass.py`

- `Stay` L68
- `.redirect_request()` L70
- `hass()` L77 → `install_setting()`, `found_hass()`
- `found_hass()` L87 → `install_setting()`, `installed_apps()`
- `ask_open()` L94 → `hass()`
- `ask()` L103 → `ask_open()`
- `hass_status()` L108 → `hass()`, `install_setting()`
- `hass_connect()` L113 → `install_setting()`, `found_hass()`, `ask()`, `write_private()`
- `rooms()` L143 → `ask()`
- `device()` L158
- `hass_home()` L164 → `ask()`, `rooms()`, `device()`, `favourites()`
- `service_for()` L175
- `hass_do()` L196 → `service_for()`, `ask()`
- `hass_history()` L202 → `ask()`
- `favourites()` L212
- `favourite()` L220 → `write_private()`, `favourites()`
- `hass_picture()` L227 → `ask_open()`

### `app/features/hass_setup.py`

- `names()` L26
- `setup()` L32 → `ask()`, `talking()`, `names()`
- `brands()` L55 → `talking()`, `names()`
- `take()` L63
- `plain()` L81
- `options()` L90
- `field()` L105 → `says()`, `options()`, `rooms()`, `states()`
- `step()` L145 → `ask()`, `talking()`, `names()`, `field()`, `plain()`
- `text()` L156 → `plain()`
- `says()` L159 → `text()`
- `rooms()` L162
- `states()` L165 → `ask()`
- `flow_error()` L199
- `add_start()` L211 → `ask()`, `step()`
- `add_step()` L217 → `ask()`, `step()`, `flow_error()`
- `add_cancel()` L233 → `ask()`
- `automation()` L240 → `clock()`, `number()`, `entity()`, `word()`, `service_for()`
- `clock()` L280
- `entity()` L286
- `automation_open()` L292 → `ask()`, `known()`
- `scene()` L301 → `entity()`, `ask()`, `word()`
- `word()` L321
- `known()` L328
- `number()` L334
- `change()` L340 → `known()`, `ask()`, `favourite()`, `automation()`, `scene()`, `talking()`, `word()`, `number()`

### `app/features/hass_socket.py`

- `Refused` L19
- `Socket` L23
- `.__init__()` L24 → `.hear()`, `.say()`, `.close()`
- `.close()` L52
- `.frame()` L56
- `.say()` L62 → `.frame()`
- `.read()` L65
- `.hear()` L71 → `.read()`, `.frame()`
- `.ask()` L91 → `.say()`, `.hear()`, `Refused`
- `talking()` L103 → `hass()`, `Socket`, `.close()`

### `app/features/home.py`

- `collection_name()` L12
- `collections()` L19 → `read_catalog()`, `collection_name()`
- `placements()` L33 → `load_settings()`
- `placed()` L41 → `placements()`
- `collection_choices()` L48 → `read_catalog()`, `collection_name()`
- `app_order()` L57 → `load_settings()`
- `dock_pins()` L74 → `load_settings()`, `save_settings()`, `installed_apps()`
- `app_folders()` L96 → `installed_apps()`, `load_settings()`
- `dock_icon_path()` L113
- `valid_search_url()` L123

### `app/features/house.py`

- `rules()` L29
- `checked()` L37
- `change()` L55 → `rules()`, `checked()`, `write_private()`
- `fits()` L73 → `is_birthdays()`
- `alarms()` L83 → `clock_get()`
- `due()` L97 → `alarms()`, `soon_events()`, `moment()`, `fits()`
- `act()` L111 → `ask()`, `hass_do()`
- `look()` L120 → `rules()`, `hass()`, `now()`, `due()`, `was_told()`, `act()`, `once()`
- `start_house()` L132
- `watch()` L133 → `look()`

### `app/features/icons.py`

- `_fetch()` L17
- `white_only()` L29
- `legible()` L37 → `white_only()`, `_fetch()`
- `_IconLinks` L73
- `.__init__()` L76
- `.handle_starttag()` L80
- `site_icon()` L91 → `_fetch()`, `_IconLinks`
- `app_icon()` L129 → `read_catalog()`, `registry_apps()`, `store_apps()`, `dashboard_icon()`, `site_icon()`
- `dashboard_icon()` L139 → `legible()`, `_fetch()`

### `app/features/inside.py`

- `has()` L19
- `events()` L25 → `calendar_state()`, `has()`, `expand()`
- `tasks()` L49 → `tasks_read()`
- `people()` L53 → `card_public()`, `carddav_state()`, `contacts_list()`, `has()`
- `notes()` L69 → `vault_list()`, `vault_search()`
- `mail()` L75 → `accounts()`
- `ask()` L81 → `find()`
- `inside()` L97 → `named_zone()`

### `app/features/iptv.py`

- `iptv_settings()` L32
- `iptv_save()` L42 → `write_private()`
- `iptv_sign()` L47
- `iptv_via()` L51 → `iptv_sign()`
- `iptv_fetch()` L55 → `open_outside()`
- `iptv_read_list()` L61 → `locate()`, `iptv_fetch()`
- `iptv_parse()` L74
- `iptv_channels()` L92 → `iptv_read_list()`, `iptv_parse()`, `iptv_settings()`
- `iptv_rewrite()` L112
- `via()` L114 → `iptv_via()`

### `app/features/journal.py`

- `good_lock()` L30
- `part_lock()` L37 → `good_lock()`
- `journal_folder()` L48 → `load_settings()`, `locate()`, `vault_list()`, `vault_walk()`
- `entry_date()` L62
- `first_line()` L74
- `shared_front()` L84
- `daily_template()` L101 → `locate()`
- `sections()` L115 → `journal_folder()`, `locate()`, `place_path()`, `vault_list()`, `vault_walk()`, `folder_note()`, `note_facts()`, `entry_date()`, `part_lock()`
- `journal()` L150 → `sections()`, `daily_template()`, `shared_front()`, `first_line()`
- `journal_search()` L163 → `sections()`
- `journal_choose()` L179 → `locate()`, `save_settings()`, `place_path()`
- `journal_start()` L188 → `vault_list()`, `locate()`, `place_path()`, `journal_choose()`
- `journal_part()` L199 → `journal_folder()`, `locate()`, `write_private()`
- `journal_lock()` L215 → `journal_folder()`, `locate()`, `part_lock()`, `write_private()`
- `journal_sealed()` L228 → `journal_folder()`, `locate()`, `part_lock()`, `links_gone()`
- `journal_relock()` L254 → `journal_folder()`, `locate()`, `part_lock()`, `write_private()`

### `app/features/journal_numbers.py`

- `beginning()` L16 → `first_line()`
- `remembered()` L27 → `properties()`, `note_facts_of()`, `sections()`, `beginning()`
- `properties()` L61
- `streak()` L79
- `since()` L89
- `numbers()` L98 → `sections()`, `properties()`, `note_facts_of()`, `since()`, `streak()`

### `app/features/leave.py`

- `leave_by()` L28 → `load_settings()`
- `outside()` L33
- `address()` L38
- `where_is()` L45 → `install_setting()`, `outside()`, `write_private()`
- `from_here()` L65 → `last_seen()`, `car_places()`, `address()`, `where_is()`
- `minutes_there()` L78 → `install_setting()`, `outside()`
- `leave()` L90 → `address()`, `leave_by()`, `from_here()`, `where_is()`, `minutes_there()`

### `app/features/links.py`

- `load()` L20
- `text()` L28
- `thing()` L34 → `text()`
- `same()` L45
- `links_of()` L49 → `load()`, `same()`
- `link_add()` L61 → `thing()`, `same()`, `load()`, `stamp()`, `write_private()`
- `link_remove()` L79 → `load()`, `write_private()`
- `links_with()` L88 → `load()`
- `links_unmatch()` L92 → `load()`, `write_private()`
- `links_gone()` L101 → `load()`, `same()`, `write_private()`
- `links_became()` L111 → `load()`, `same()`, `write_private()`
- `links_moved()` L127 → `load()`, `write_private()`

### `app/features/local_media.py`

- `media_root()` L31 → `install_setting()`, `locate()`, `place_path()`
- `local_cached()` L38
- `remake()` L41 → `make()`
- `gallery_local()` L61 → `media_root()`, `local_cached()`
- `make()` L66
- `documents_local()` L93 → `local_cached()`, `media_root()`
- `make()` L101
- `exif_thumbnail()` L137

### `app/features/lookback.py`

- `span()` L18
- `events()` L26 → `calendar_events()`, `is_birthdays()`
- `tasks()` L31 → `span()`, `tasks_done()`
- `photos()` L36 → `span()`, `immich_json()`, `gallery_asset_lite()`
- `places()` L48 → `span()`, `between()`
- `heard()` L57 → `played()`
- `time()` L72 → `spent()`
- `lookback()` L82 → `named_zone()`, `span()`

### `app/features/mail.py`

- `MailError` L49
- `accounts()` L62
- `account_public()` L71 → `smtp_of()`, `addresses()`
- `smtp_of()` L82
- `addresses()` L90
- `account()` L95 → `accounts()`, `MailError`
- `connect()` L102 → `accounts()`, `MailError`, `log_in()`, `log_out()`, `why()`, `write_private()`, `forget()`, `account_public()`
- `field()` L105 → `MailError`
- `disconnect()` L165 → `account()`, `write_private()`, `accounts()`, `all_pins()`, `forget()`
- `Box` L178
- `.drop()` L189 → `log_out()`
- `forget()` L198
- `log_in()` L210 → `MailError`, `log_out()`
- `log_out()` L240
- `why()` L248
- `with_box()` L263 → `account()`, `Box`, `MailError`, `log_in()`, `work()`, `why()`
- `quoted()` L300
- `good()` L305 → `MailError`
- `choose()` L313 → `MailError`, `quoted()`
- `folders_in()` L344 → `folder_name()`
- `folders()` L377 → `with_box()`
- `work()` L378 → `folders_in()`, `good()`, `quoted()`
- `to_text()` L391
- `decoded()` L400 → `to_text()`
- `named()` L412
- `people()` L453 → `decoded()`, `named()`, `rejoined()`
- `when()` L460
- `header_facts()` L468 → `decoded()`, `people()`, `when()`
- `fetched()` L473
- `listed()` L492 → `header_facts()`, `when()`
- `with_them()` L509 → `quoted()`
- `searching()` L515 → `with_them()`, `quoted()`
- `look()` L532 → `searching()`, `good()`
- `messages()` L546 → `with_box()`
- `work()` L551 → `choose()`, `look()`, `pins()`, `keep_pins()`, `good()`, `fetched()`, `listed()`
- `find()` L582 → `found_in()`
- `between()` L587 → `found_in()`
- `found_in()` L593 → `with_box()`
- `work()` L594 → `folders_in()`, `good()`, `choose()`, `look()`, `fetched()`, `listed()`
- `unread()` L609 → `with_box()`
- `work()` L611 → `folders_in()`, `good()`, `choose()`, `fetched()`, `listed()`
- `arrived()` L626 → `with_box()`
- `work()` L635 → `choose()`, `good()`, `fetched()`, `listed()`
- `raw_message()` L654 → `MailError`, `with_box()`
- `work()` L663 → `choose()`, `fetched()`, `good()`, `MailError`
- `numbers()` L682 → `MailError`
- `mark()` L692 → `numbers()`, `with_box()`
- `work()` L695 → `choose()`, `good()`
- `all_pins()` L705
- `pins()` L713 → `all_pins()`
- `keep_pins()` L719 → `change()`, `pins()`, `all_pins()`, `write_private()`
- `pin()` L729 → `numbers()`, `with_box()`
- `change()` L732 → `MailError`
- `work()` L738 → `choose()`, `keep_pins()`
- `take_out()` L744 → `good()`
- `put()` L757 → `good()`, `quoted()`, `take_out()`
- `move()` L767 → `numbers()`, `with_box()`
- `work()` L770 → `folders_in()`, `good()`, `MailError`, `choose()`, `put()`
- `delete()` L778 → `numbers()`, `with_box()`
- `work()` L783 → `folders_in()`, `good()`, `MailError`, `choose()`, `take_out()`, `put()`
- … and 5 less-connected functions

### `app/features/mail_drafts.py`

- `place()` L22 → `MailError`
- `where()` L33
- `take_away()` L42 → `folders_in()`, `good()`, `choose()`, `take_out()`, `with_box()`
- `work()` L44 → `folders_in()`, `good()`, `choose()`, `take_out()`
- `save()` L57 → `place()`, `MailError`, `account()`, `original()`, `compose()`, `folders_in()`, `good()`, `choose()`, `quoted()`, `with_box()`, +6
- `work()` L70 → `folders_in()`, `good()`, `MailError`, `quoted()`
- `there()` L75 → `choose()`, `good()`, `quoted()`
- `drop()` L102 → `place()`, `where()`, `take_away()`

### `app/features/mail_find.py`

- `mail_id()` L10 → `MailError`, `choose()`, `good()`, `fetched()`, `with_box()`
- `work()` L14 → `choose()`, `good()`, `fetched()`, `MailError`
- `mail_where()` L24 → `MailError`, `folders_in()`, `good()`, `choose()`, `quoted()`, `fetched()`, `listed()`, `with_box()`
- `work()` L29 → `folders_in()`, `good()`, `choose()`, `quoted()`, `fetched()`, `listed()`, `MailError`

### `app/features/mail_make.py`

- `shown()` L17
- `invitation()` L21 → `parse()`, `events()`, `shown()`
- `written()` L41 → `header_facts()`, `find_dates()`, `shown()`
- `mail_about()` L57 → `header_facts()`, `invitation()`, `written()`
- `file_to_documents()` L67 → `MailError`, `good_name()`, `documents_status()`, `paperless_post_file()`, `media_root()`, `unique_name()`

### `app/features/mail_message.py`

- `Clean` L31
- `.__init__()` L34
- `.picture()` L40
- `.handle_starttag()` L52 → `.picture()`
- `.handle_startendtag()` L84 → `.handle_starttag()`
- `.handle_endtag()` L88
- `.handle_data()` L98
- `Words` L109
- `.__init__()` L113
- `.handle_starttag()` L117
- `.handle_endtag()` L123
- `.handle_data()` L129
- `.words()` L133
- `Message` L138
- `.__init__()` L141 → `.find_leaves()`, `.bodies()`
- `.find_leaves()` L147
- `.is_file()` L155
- `.bodies()` L158 → `.is_file()`
- `.words()` L174 → `to_text()`
- `.content()` L178
- `.is_html()` L185
- `.text()` L188 → `.words()`
- `.quote()` L191 → `.plainly()`, `.text()`
- `.plainly()` L195 → `.bodies()`, `.words()`, `Words`
- `.cid()` L215
- `.files()` L218 → `.words()`, `.cid()`, `.is_file()`
- `.file_name()` L232 → `decoded()`
- `.about()` L241 → `.content()`, `.file_name()`, `.files()`, `header_facts()`, `.quote()`, `people()`, `.page()`, `.text()`
- `.page()` L257 → `.cid()`, `.content()`, `Clean`, `.words()`

### `app/features/mail_send.py`

- `written()` L31
- `in_ascii()` L36
- `recipients()` L46 → `named()`, `in_ascii()`, `MailError`
- `original()` L63 → `Message`, `raw_message()`, `spot()`
- `spot()` L71
- `thread()` L75
- `compose()` L88 → `thread()`, `attach()`, `addresses()`, `MailError`, `in_ascii()`, `written()`, `recipients()`
- `attach()` L123 → `written()`, `MailError`
- `hand_over()` L142 → `smtp_of()`, `MailError`, `why()`, `plain()`
- `plain()` L184
- `keep_copy()` L188 → `folders_in()`, `good()`, `MailError`, `choose()`, `quoted()`, `with_box()`
- `work()` L193 → `folders_in()`, `good()`, `MailError`, `choose()`, `quoted()`
- `mark_answered()` L204 → `choose()`, `with_box()`
- `work()` L205 → `choose()`
- `send()` L211 → `MailError`, `account()`, `original()`, `compose()`, `hand_over()`, `keep_copy()`, `mark_answered()`, `spot()`

### `app/features/maintenance.py`

- `maint_logs_dir()` L29
- `maint_scripts_dir()` L33
- `maint_logs()` L40 → `maint_logs_dir()`
- `maint_result()` L50
- `maint_status()` L72 → `maint_logs()`, `maint_result()`, `maint_scripts_dir()`, `load_settings()`, `maint_time()`, `maint_logs_dir()`
- `maint_rule()` L117
- `maint_on()` L148
- `maint_time()` L160 → `maint_on()`
- `maint_schedule_tick()` L173 → `load_settings()`, `maint_time()`, `notify()`, `load_actions()`, `queue_action()`, `save_settings()`
- `set_maint_schedule()` L211 → `maint_rule()`, `load_settings()`, `maint_time()`, `save_settings()`, `maint_status()`
- `maint_scheduler()` L234 → `maint_schedule_tick()`

### `app/features/monica.py`

- `monica_conn()` L24 → `install_setting()`, `installed_apps()`
- `monica_json()` L39 → `monica_conn()`
- `monica_error()` L53
- `contacts_status()` L72 → `monica_conn()`, `monica_json()`
- `contacts_connect()` L89 → `monica_json()`, `monica_error()`, `write_private()`, `monica_conn()`
- `contact_card()` L108
- `contacts_list()` L119 → `monica_json()`, `contact_card()`
- `contact_detail()` L130 → `monica_json()`, `contact_card()`, `monica_conn()`
- `contact_fields_body()` L149
- `contacts_write()` L168 → `contact_fields_body()`, `monica_json()`

### `app/features/music.py`

- `music_dir()` L40 → `install_setting()`, `locate()`, `place_path()`
- `music_song()` L49
- `music_scan()` L72 → `read_tags()`, `music_song()`, `write_private()`, `music_playlist()`, `music_dir()`
- `music_library()` L135 → `music_dir()`
- `music_item()` L146 → `locate()`, `music_dir()`, `place_path()`
- `music_track()` L166 → `music_item()`, `music_song()`, `read_tags()`, `music_dir()`
- `music_playlist()` L179 → `locate()`, `place_on()`, `place_path()`
- `write_playlist()` L234 → `music_dir()`, `music_item()`
- `music_plays()` L253
- `music_played()` L261 → `music_plays()`, `write_private()`
- `music_played_list()` L272 → `music_plays()`, `write_private()`
- `music_cover()` L281 → `read_cover()`
- `music_lyrics()` L295 → `read_lyrics()`

### `app/features/navidrome.py`

- `navidrome()` L32 → `install_setting()`, `installed_apps()`
- `navidrome_call()` L46
- `navidrome_id()` L58 → `navidrome_call()`
- `navidrome_scrobble()` L75 → `navidrome()`
- `send()` L84 → `navidrome_id()`, `navidrome_call()`
- `navidrome_matcher()` L94
- `close()` L109
- `artists()` L112
- `best()` L116 → `artists()`, `close()`
- `score()` L119
- `match()` L126 → `close()`, `best()`, `artists()`
- `navidrome_songs()` L143 → `navidrome_call()`
- `music_favorites()` L168
- `save_favorites()` L180 → `write_private()`
- `navidrome_seen()` L184 → `music_favorites()`, `save_favorites()`
- `music_favorite()` L194 → `music_favorites()`, `save_favorites()`, `navidrome()`
- `send()` L209 → `navidrome_id()`, `navidrome_call()`, `navidrome_seen()`
- `navidrome_sync()` L227 → `navidrome()`, `navidrome_call()`, `navidrome_bring()`
- `navidrome_bring()` L251 → `navidrome_matcher()`, `navidrome_songs()`, `match()`, `navidrome_call()`, `music_favorites()`, `save_favorites()`, `navidrome_id()`
- `music_counts()` L303

### `app/features/news.py`

- `Stay` L29
- `.redirect_request()` L31
- `miniflux()` L38 → `install_setting()`, `found_miniflux()`
- `found_miniflux()` L48 → `install_setting()`, `installed_apps()`
- `ask()` L55 → `news_alone()`, `ask()`, `miniflux()`
- `news_alone()` L71 → `local_on()`, `miniflux()`
- `news_on()` L76 → `local_on()`, `miniflux()`
- `said()` L80
- `news_status()` L88 → `miniflux()`, `news_alone()`, `folder_shown()`, `opml_file()`, `install_setting()`
- `news_connect()` L95 → `install_setting()`, `found_miniflux()`, `ask()`, `write_private()`
- `news_feeds()` L123 → `ask()`
- `about()` L139
- `news_entries()` L148 → `ask()`, `about()`
- `Article` L168
- `.__init__()` L173 → `.__init__()`
- `.picture()` L177 → `.picture()`
- `.handle_starttag()` L181 → `joined()`, `.handle_starttag()`, `.handle_data()`, `.handle_endtag()`
- `joined()` L196
- `news_page()` L208 → `ask()`, `Article`
- `news_picture()` L219 → `miniflux()`
- `news_icon()` L229 → `ask()`
- `news_star()` L241 → `ask()`
- `news_read_all()` L247 → `ask()`
- `news_add()` L257 → `ask()`

### `app/features/news_local.py`

- `NewsError` L55
- `.__init__()` L58
- `folder_shown()` L63 → `install_setting()`
- `local_on()` L67 → `locate()`, `places_on()`, `folder_shown()`
- `number_of()` L73
- `opml_file()` L78 → `locate()`, `places_on()`, `folder_shown()`
- `opml()` L85 → `opml_file()`, `folder_shown()`, `NewsError`
- `opml_save()` L99 → `write()`, `opml_file()`
- `named()` L104
- `outlines()` L108
- `walk()` L112 → `named()`
- `followed()` L125 → `opml()`, `outlines()`, `named()`, `number_of()`
- `group_in()` L137
- `walk()` L139 → `named()`
- `category_named()` L152 → `followed()`, `number_of()`, `NewsError`
- `db()` L161
- `sql()` L176 → `db()`
- `marks()` L181
- `may_fetch()` L187 → `_public()`
- `Redirects` L196
- `.__init__()` L197
- `.redirect_request()` L200 → `may_fetch()`
- `fetch()` L204 → `may_fetch()`, `NewsError`, `Redirects`
- `why_not()` L227
- `words_of()` L243
- `xml_of()` L249
- `when()` L266
- `text_of()` L279
- `atom_html()` L287
- `read_feed()` L298 → `xml_of()`, `text_of()`, `words_of()`, `atom_html()`, `when()`
- `keep_entries()` L349 → `db()`, `words_of()`
- `look_at()` L364 → `sql()`, `fetch()`, `keep_entries()`, `read_feed()`, `look_for_icon()`
- `failed()` L390 → `db()`, `why_not()`
- `look()` L397 → `marks()`, `sql()`, `failed()`
- `look_for_icon()` L409 → `sql()`, `fetch()`, `.of()`
- `page_text()` L434
- `Links` L442
- `.__init__()` L445
- `.of()` L454 → `page_text()`
- `discover()` L460 → `fetch()`, `NewsError`, `why_not()`, `read_feed()`, `.of()`
- `Page` L488
- `.handle_starttag()` L500
- `.handle_startendtag()` L516 → `.handle_starttag()`
- `text_in()` L536
- `html_in()` L542 → `attrs_in()`
- `attrs_in()` L550
- `whole_article()` L557 → `Page`, `page_text()`, `text_in()`, `NewsError`, `html_in()`, `words_of()`
- `ask()` L587 → `followed()`, `number_of()`, `feeds_now()`, `sql()`, `entries()`, `entry()`, `shaped()`, `fetch_article()`, `marks()`, `refresh()`, +14
- `feeds_now()` L660 → `sql()`, `followed()`, `number_of()`
- `the_feed()` L672 → `followed()`, `NewsError`
- `entry()` L679 → `sql()`, `NewsError`
- `shaped()` L686
- `entries()` L693 → `marks()`, `sql()`, `shaped()`
- `fetch_article()` L709 → `NewsError`, `followed()`, `fetch()`, `why_not()`, `whole_article()`
- `follow()` L720 → `followed()`, `number_of()`, `NewsError`, `fetch()`, `read_feed()`, `why_not()`, `opml()`, `group_in()`, `opml_save()`, `keep_entries()`, +2
- `change()` L743 → `opml()`, `number_of()`, `outlines()`, `NewsError`, `group_in()`, `opml_save()`, `sql()`
- `drop_category()` L763 → `opml()`, `outlines()`, `NewsError`, `named()`, `opml_save()`
- `bring_in()` L774 → `opml()`, `outlines()`, `group_in()`, `opml_save()`
- `refresh()` L792 → `look()`
- `news_keeper()` L799 → `opml_file()`, `sql()`, `followed()`, `look()`
- … and 4 less-connected functions

### `app/features/notes.py`

- `default_vault()` L41 → `install_setting()`, `locate()`
- `vault_list()` L50 → `default_vault()`, `load_settings()`, `locate()`
- `note_facts()` L60 → `note_facts_of()`
- `note_facts_of()` L79
- `vault_walk()` L96
- `vault_index()` L115 → `locate()`, `vault_walk()`, `note_facts()`
- `vault_search()` L145 → `locate()`, `vault_walk()`, `note_facts()`
- `link_target()` L172
- `link_href()` L191
- `note_rewrite()` L202
- `folder_note()` L210
- `key()` L213
- `page_of()` L222 → `folder_note()`
- `page_lines()` L230
- `page_links()` L259 → `link_target()`
- `page_add()` L266 → `page_lines()`
- `page_link()` L292 → `link_href()`
- `page_take()` L303 → `page_lines()`, `link_target()`, `inside()`
- `page_list()` L318 → `page_of()`, `page_take()`, `link_href()`, `folder_note()`, `page_links()`, `page_link()`, `note_rewrite()`, `page_add()`
- `inside()` L326
- `vault_list_note()` L360 → `locate()`, `vault_walk()`, `page_list()`
- `vault_rename()` L372 → `locate()`, `vault_walk()`, `links_moved()`, `note_rewrite()`, `page_list()`, `page_of()`
- `fix_md()` L404 → `link_target()`, `link_href()`, `moved()`
- `fix_wiki()` L412 → `link_target()`, `moved()`

### `app/features/notes_mail.py`

- `note_settings()` L43 → `load_settings()`
- `valid_note_settings()` L53 → `recipients()`
- `note_state()` L67 → `accounts()`, `addresses()`, `note_settings()`
- `ours()` L72 → `accounts()`, `addresses()`
- `tell()` L78 → `note_settings()`, `open_lately()`
- `write()` L89
- `send_notes()` L98 → `accounts()`, `MailError`, `addresses()`, `write()`, `compose()`, `hand_over()`, `note_settings()`
- `hold()` L114
- `sender()` L127 → `hold()`, `note_settings()`, `send_notes()`
- `start_notes_mail()` L151

### `app/features/notifications.py`

- `load_notifications()` L34
- `notify()` L42 → `load_notifications()`, `write_private()`, `tell()`
- `update_notifications()` L54 → `load_notifications()`, `write_private()`
- `Watcher` L66
- `.__init__()` L70
- `.apps()` L78 → `installed_apps()`, `app_status()`, `notify()`
- `.jobs()` L94 → `read_job()`, `available_apps()`, `installed_apps()`, `notify()`, `load_actions()`
- `.machine()` L124 → `device_info()`, `notify()`
- `.updates()` L137 → `image_updates()`, `notify()`
- `.run()` L149

### `app/features/outside.py`

- `_public()` L11
- `_Trail` L24
- `.__init__()` L27
- `.arrived()` L30
- `_checked()` L40
- `connect()` L42
- `_Http` L52
- `.__init__()` L53
- `.http_open()` L57 → `_checked()`
- `_Https` L61
- `.__init__()` L62
- `.https_open()` L66 → `_checked()`
- `open_outside()` L70 → `_Trail`, `_Http`, `_Https`

### `app/features/pasted.py`

- `picture_type()` L16
- `keep_picture()` L27 → `place_host()`

### `app/features/places.py`

- `database()` L43
- `opened` L57
- `.__enter__()` L60 → `database()`
- `.__exit__()` L69
- `metres()` L78
- `stays_in()` L85 → `metres()`
- `centre()` L90
- `leave()` L93 → `centre()`, `metres()`
- `work_out()` L119 → `stays_in()`, `metres()`
- `fetch()` L139 → `dawarich_json()`
- `refresh()` L161 → `opened`, `fetch()`, `work_out()`, `towns()`
- `photos()` L183 → `immich_json()`
- `towns()` L195 → `opened`, `photos()`, `metres()`
- `places_keeper()` L215 → `dawarich()`, `refresh()`
- `called()` L228
- `nights_in()` L232
- `places_all()` L243 → `opened`, `nights_in()`, `called()`
- `path_length()` L268 → `metres()`
- `day()` L272 → `opened`, `path_length()`, `called()`
- `place()` L298 → `opened`, `metres()`, `photos()`, `called()`
- `events_at()` L318 → `named_zone()`, `opened`, `calendar_events()`
- `change()` L338 → `opened`
- `merge()` L354 → `opened`
- `between()` L366 → `dawarich()`, `refresh()`, `opened`, `called()`

### `app/features/plans.py`

- `ends()` L11
- `plan()` L17 → `tasks_by_id()`, `calendar_write()`, `link_add()`
- `plans()` L29 → `links_with()`, `tasks_by_id()`
- `todo()` L37 → `tasks_read()`, `links_with()`, `calendar_find_uid()`

### `app/features/podcasts_local.py`

- `pods_status()` L22 → `abs_conn()`, `pods_roots()`, `abs_json()`
- `pods_connect()` L45 → `abs_conn()`, `abs_json()`, `write_private()`
- `pods_roots()` L66 → `install_setting()`, `places_on()`, `locate()`
- `pods_natural()` L79
- `pods_tags()` L83 → `read_tags()`
- `pods_clean_title()` L93
- `pods_scan()` L98 → `pods_roots()`, `pods_natural()`, `pods_tags()`, `pods_episode_date()`
- `pods_episode_date()` L153
- `pods_local()` L163 → `pods_scan()`
- `pods_rel()` L171
- `pods_local_episode()` L175 → `pods_clean_title()`, `pods_rel()`, `pods_episode_date()`
- `pods_local_library()` L180 → `pods_local()`, `pods_local_episode()`, `pods_progress()`
- `pods_local_item()` L193 → `pods_local()`, `pods_clean_title()`, `pods_text()`, `read_comment()`, `pods_local_episode()`
- `pods_local_file()` L220 → `pods_local()`, `pods_rel()`
- `pods_local_play()` L229 → `pods_local()`, `pods_rel()`, `pods_clean_title()`, `pods_progress()`
- `pods_progress()` L255
- `pods_progress_set()` L263 → `pods_progress()`, `write_private()`
- `pods_cover()` L272 → `abs_open()`, `pods_local()`, `read_cover()`

### `app/features/radio.py`

- `radio_stations()` L34
- `radio_save()` L43 → `write_private()`
- `radio_url()` L47
- `radio_parse()` L57 → `radio_url()`
- `radio_add()` L92 → `radio_save()`, `radio_stations()`
- `radio_open()` L111 → `open_outside()`
- `radio_follow()` L135 → `radio_parse()`, `radio_open()`
- `radio_title()` L146

### `app/features/radio_logos.py`

- `_PublicRedirects` L46
- `.redirect_request()` L49 → `_public()`
- `_web_get()` L56 → `_public()`
- `image_size()` L78
- `_logo_words()` L121
- `_logo_core()` L128
- `_logo_named()` L134 → `_logo_words()`
- `_logo_stream()` L150
- `_logo_stem()` L159
- `_logo_site()` L167
- `_radio_browser()` L173 → `_web_get()`
- `_StationPage` L188
- `.__init__()` L191 → `.__init__()`
- `.handle_starttag()` L195 → `.handle_starttag()`
- `radio_logo_find()` L203 → `_logo_core()`, `_logo_words()`, `_logo_stream()`, `radio_open()`, `_radio_browser()`, `_logo_stem()`, `_logo_site()`, `_logo_named()`, `_web_get()`, `_StationPage`, +1
- `_logo_key()` L333
- `radio_logo_file()` L337 → `_logo_key()`
- `radio_logo_due()` L346 → `radio_logo_file()`, `_logo_key()`
- `radio_logo_look()` L356 → `radio_logo_find()`, `radio_stations()`, `_logo_key()`, `write_private()`
- `_radio_logos_look()` L377 → `radio_logo_due()`, `radio_stations()`, `radio_logo_look()`
- `radio_logos_soon()` L391 → `radio_logo_due()`, `radio_stations()`
- `radio_logo_forget()` L401 → `_logo_key()`
- `radio_listed()` L409 → `radio_stations()`, `_logo_key()`

### `app/features/ready.py`

- `words_in()` L27 → `search_key()`
- `about()` L31 → `words_in()`
- `named()` L37 → `words_in()`
- `notes()` L47 → `journal_folder()`, `vault_list()`, `locate()`, `vault_walk()`, `named()`
- `files()` L60 → `searched()`, `named()`, `locate()`, `file_kind()`
- `tasks()` L77 → `named()`, `tasks_read()`
- `earlier()` L87 → `calendar_state()`, `expand()`
- `memo()` L99 → `locate()`, `earlier()`, `file_kind()`, `named()`
- `ready()` L114 → `named_zone()`, `about()`, `files()`, `notes()`, `memo()`, `tasks()`

### `app/features/search.py`

- `search_key()` L28
- `index_places()` L33 → `places_on()`, `nested()`, `search_key()`
- `search_indexer()` L66 → `index_places()`
- `partly()` L71
- `searched()` L88
- `search_files()` L94 → `file_kind()`, `search_key()`

### `app/features/shares.py`

- `shares()` L27
- `share_paths()` L40 → `shares()`
- `share_file()` L48 → `shares()`, `locate()`

### `app/features/status.py`

- `_up()` L19 → `local_address()`
- `app_status()` L40 → `port_status()`
- `port_status()` L48

### `app/features/tasks.py`

- `tasks_local()` L25
- `tasks_local_save()` L38 → `write_private()`
- `local_id()` L42
- `local_projects()` L48
- `tasks_status()` L54 → `vikunja()`, `vk()`, `tasks_move_in()`
- `tasks_connected()` L74 → `vikunja()`
- `tasks_move_in()` L79 → `vk_body()`, `tasks_local_save()`, `tasks_local()`, `vk_projects()`, `vk_all()`, `vk()`
- `vk_body()` L126 → `task_html()`
- `task_fields()` L153
- `tasks_read()` L203 → `tasks_connected()`, `tasks_read_local()`, `vk_projects()`, `vk_all()`, `vk_id()`, `vk()`, `vk_task()`, `vk_date()`
- `tasks_done()` L241 → `tasks_connected()`, `vk_all()`, `vk_task()`, `tasks_local()`
- `tasks_read_local()` L262 → `tasks_local()`, `local_projects()`
- `tasks_by_id()` L296 → `tasks_connected()`, `tasks_local()`, `vk()`, `vk_id()`, `vk_task()`
- `ask()` L303 → `vk()`, `vk_id()`, `vk_task()`
- `tasks_write()` L318 → `tasks_connected()`, `tasks_local()`, `tasks_write_local()`, `tasks_local_save()`, `vk_id()`, `task_fields()`, `vk_body()`, `vk()`, `vk_projects()`, `vk_task()`, +1
- `task_next_due()` L430
- `tasks_write_local()` L450 → `task_fields()`, `local_id()`, `task_next_due()`, `links_gone()`, `local_projects()`

### `app/features/terminal.py`

- `terminal_enabled()` L28 → `read_env_file()`
- `terminal_sessions()` L36
- `open_()` L39
- `started()` L48
- `terminal_folder()` L60
- `terminal_append()` L65
- `close_terminals()` L73 → `terminal_sessions()`, `terminal_append()`
- `terminal_socket()` L78
- `terminal_ended()` L89
- `WebSocket` L96
- `.__init__()` L103
- `.frame()` L109
- `.send()` L114 → `.frame()`
- `.close()` L123 → `.frame()`
- `.read()` L133
- `.receive()` L139 → `.read()`, `.close()`, `.frame()`
- `TerminalRelay` L176
- `.__init__()` L190
- `.run()` L199 → `.wait_for_host()`, `.through_socket()`, `.through_files()`
- `.from_page()` L225 → `.typed()`, `.control()`
- `.to_host()` L240
- `.typed()` L243 → `.to_host()`, `terminal_append()`
- `.control()` L250 → `.send_size()`, `.to_host()`, `terminal_append()`
- `.send_size()` L265 → `.to_host()`, `write_private()`
- `.tick()` L274 → `admin_on()`
- `.wait_for_host()` L288 → `.tick()`, `terminal_ended()`, `terminal_socket()`, `terminal_append()`
- `.through_socket()` L313 → `.send_size()`, `.tick()`, `terminal_ended()`
- `.through_files()` L355 → `.send_size()`, `.tick()`, `terminal_ended()`

### `app/features/time_spent.py`

- `database()` L22
- `opened` L37
- `.__enter__()` L40 → `database()`
- `.__exit__()` L49
- `prefs()` L58 → `load_settings()`
- `day_of()` L65
- `whole()` L72
- `told()` L76 → `prefs()`, `day_of()`, `whole()`, `opened`
- `spent()` L106 → `opened`, `day_of()`
- `played()` L114 → `opened`, `day_of()`
- `listed()` L121 → `opened`, `day_of()`
- `advice()` L127 → `day_of()`, `spent()`, `prefs()`
- `change()` L159 → `prefs()`, `save_settings()`
- `forget()` L175 → `opened`

### `app/features/today.py`

- `mail()` L14 → `accounts()`, `unread()`
- `ask()` L20 → `unread()`
- `falls()` L34
- `birthdays()` L43 → `carddav_state()`, `falls()`
- `today()` L59 → `named_zone()`

### `app/features/together.py`

- `mail()` L19 → `accounts()`, `between()`
- `ask()` L24 → `between()`
- `called()` L38 → `words_in()`, `carddav_state()`
- `says()` L51 → `words_in()`
- `events()` L60 → `called()`, `says()`, `calendar_state()`, `is_birthdays()`, `expand()`
- `photos()` L85 → `immich_json()`, `gallery_asset_lite()`
- `together()` L101 → `named_zone()`

### `app/features/transfers.py`

- `start_task()` L22
- `run()` L30 → `work()`
- `tree_size()` L42
- `copy_item()` L55
- `remove_item()` L73
- `transfer()` L80 → `start_task()`, `place_path()`, `links_moved()`, `unique_name()`
- `moved()` L84 → `place_path()`, `links_moved()`
- `work()` L101 → `tree_size()`, `unique_name()`, `copy_item()`, `remove_item()`, `moved()`

### `app/features/updates.py`

- `normalize_image()` L17
- `image_updates()` L31 → `installed_apps()`, `local_address()`, `normalize_image()`

### `app/features/videos.py`

- `jf_conn()` L38 → `install_setting()`, `installed_apps()`
- `jf_open()` L52 → `jf_conn()`
- `jf_json()` L65 → `jf_open()`
- `jf_error()` L74
- `jf_user()` L82 → `jf_conn()`
- `jf_item()` L89
- `jf_home()` L105 → `jf_user()`, `jf_json()`, `jf_item()`
- `jf_library()` L127 → `jf_user()`, `jf_json()`, `jf_item()`
- `jf_detail()` L135 → `jf_user()`, `jf_item()`, `jf_json()`, `jf_library()`
- `jf_search()` L150 → `jf_user()`, `jf_json()`, `jf_item()`
- `videos_status()` L156 → `jf_conn()`, `videos_roots()`, `jf_json()`
- `videos_connect()` L174 → `jf_conn()`, `jf_json()`, `write_private()`
- `videos_roots()` L200 → `places_on()`, `install_setting()`, `locate()`
- `videos_progress()` L213
- `videos_local_item()` L221
- `videos_local()` L228 → `videos_progress()`, `videos_roots()`, `pods_natural()`, `videos_local_item()`
- `videos_progress_set()` L259 → `locate()`, `videos_progress()`, `write_private()`, `jf_user()`, `jf_json()`

### `app/features/vikunja.py`

- `vikunja()` L30 → `install_setting()`, `installed_apps()`
- `vk()` L42 → `vikunja()`
- `vk_all()` L71 → `vk()`
- `task_text()` L85
- `task_html()` L98
- `vk_date()` L105
- `vk_task()` L112 → `task_text()`, `vk_date()`
- `vk_projects()` L131 → `vk()`
- `vk_id()` L146

### `app/features/wallpaper.py`

- `wallpaper_dirs()` L10 → `install_setting()`, `locate()`
- `custom_wallpapers()` L19 → `wallpaper_dirs()`
- `wallpaper_options()` L34 → `custom_wallpapers()`
- `wallpaper_path()` L41 → `custom_wallpapers()`
- `selected_wallpaper_id()` L49 → `load_settings()`, `wallpaper_path()`, `custom_wallpapers()`

### `app/features/widgets.py`

- `widget_catalog()` L13
- `selected_widgets()` L22 → `widget_catalog()`, `load_settings()`
- `widget_data()` L31 → `installed_apps()`, `app_status()`, `device_info()`, `backups_info()`

### `app/features/year.py`

- `top()` L31
- `months()` L35
- `time()` L41 → `spent()`, `top()`
- `heard()` L53 → `played()`, `top()`
- `spread()` L64
- `photos()` L72 → `immich_json()`, `gallery_asset_lite()`, `spread()`, `top()`, `months()`
- `places()` L100 → `between()`, `top()`
- `events()` L116 → `is_birthdays()`, `calendar_events()`, `carddav_state()`, `accounts()`, `top()`, `months()`
- `tasks()` L144 → `tasks_done()`, `months()`, `top()`
- `journal()` L157 → `numbers()`, `remembered()`
- `year()` L171 → `named_zone()`

### `app/features/year_apps.py`

- `top()` L29
- `by_month()` L33
- `ticked()` L38 → `vault_list()`, `locate()`, `vault_walk()`, `note_facts()`
- `notes()` L65 → `ticked()`, `by_month()`, `top()`
- `videos()` L75 → `jf_json()`, `jf_user()`, `top()`
- `books()` L97 → `books_state()`, `book_names()`, `abs_conn()`, `abs_json()`, `abs_item()`
- `news()` L120 → `news_on()`, `news_alone()`, `sql()`, `followed()`, `top()`, `ask()`
- `one_mailbox()` L140 → `with_box()`
- `work()` L145 → `folders_in()`, `good()`, `choose()`, `fetched()`, `listed()`
- `mail()` L168 → `accounts()`, `carddav_state()`, `top()`
- `documents()` L198 → `paperless_json()`, `locate()`, `by_month()`, `top()`

### `app/features/year_music.py`

- `navidrome_db()` L24
- `values()` L30
- `logged()` L39 → `navidrome_db()`, `install_setting()`, `values()`
- `listens()` L74 → `logged()`, `music_library()`, `played()`
- `year_of()` L96
- `most()` L101
- `music()` L105 → `listens()`, `year_of()`, `playlists()`, `most()`, `streak()`, `one_month()`
- `one_month()` L159 → `most()`
- `playlists()` L167 → `listed()`, `most()`

### `app/ical.py`

- `parse()` L22 → `parse_line()`
- `parse_line()` L45
- `text()` L76
- `prop()` L81
- `props()` L89
- `zones()` L95 → `prop()`, `named_zone()`
- `named_zone()` L117
- `value_of()` L132 → `named_zone()`
- `values_of()` L153 → `value_of()`
- `duration()` L158
- `local()` L168
- `events()` L180 → `zones()`, `prop()`, `value_of()`, `local()`, `duration()`, `text()`, `props()`, `values_of()`
- `rrule()` L219
- `month_days()` L242
- `nth()` L248
- `period()` L261 → `day_in()`, `month_days()`, `nth()`
- `day_in()` L322 → `month_days()`
- `periods_before()` L327
- `starts()` L341 → `periods_before()`, `period()`
- `until_of()` L374 → `value_of()`, `local()`
- `instant()` L388
- `expand()` L393 → `rrule()`, `local()`, `starts()`, `until_of()`, `add_occurrence()`
- `sort_key()` L438
- `add_occurrence()` L442 → `instant()`, `iso()`
- `iso()` L472
- `escape()` L478
- `fold()` L483
- `param_text()` L498
- `serialize()` L505 → `fold()`
- `emit()` L510 → `param_text()`
- `_reindex()` L526
- `remove()` L532 → `_reindex()`
- `put()` L538 → `_reindex()`
- `add()` L552
- `when_text()` L556
- `offset_text()` L570
- `vtimezone()` L577 → `offset_text()`, `month_days()`
- `rrule_text()` L613

### `app/mcp/ask.py`

- `Failed` L13
- `Asked` L17
- `.__init__()` L22
- `.arg()` L27
- `.admin()` L30
- `.send()` L35
- `.send_json()` L38 → `.send()`
- `.send_gzipped()` L41 → `.send()`
- `.pass_on()` L45 → `.send()`
- `ask()` L49 → `find()`, `Failed`, `places_on()`, `Asked`
- `get()` L66 → `ask()`
- `post()` L70 → `ask()`
- `picture()` L74 → `ask()`

### `app/mcp/keys.py`

- `load()` L21
- `hashed()` L29
- `listed()` L33 → `load()`
- `make()` L37 → `load()`, `hashed()`, `write_private()`
- `remove()` L54 → `write_private()`, `load()`
- `whose()` L59 → `hashed()`, `load()`, `write_private()`
- `too_many()` L71
- `log()` L78 → `write_private()`, `load()`
- `logged()` L83 → `load()`

### `app/mcp/registry.py`

- `Tool` L35
- `.schema()` L44
- `.listed()` L52 → `.schema()`
- `.checked()` L56 → `Failed`, `.schema()`
- `tool()` L74
- `add()` L77 → `Tool`
- `allowed()` L85

### `app/mcp/server.py`

- `Wrong` L43
- `.__init__()` L44
- `answer()` L49 → `wrong()`, `version()`, `named()`
- `wrong()` L72
- `version()` L76 → `unsupported()`, `Wrong`, `plain()`
- `plain()` L100
- `unsupported()` L110 → `Wrong`
- `named()` L114
- `capabilities()` L118
- `unknown()` L124 → `Wrong`
- `initialize()` L128 → `capabilities()`, `named()`
- `discover()` L133 → `capabilities()`
- `tools_list()` L137 → `allowed()`
- `tools_call()` L141 → `allowed()`, `Wrong`, `too_many()`, `Failed`, `log()`
- `prompts()` L160
- `prompts_list()` L164 → `prompts()`
- `prompts_get()` L169 → `prompts()`, `Wrong`
- `resources()` L186 → `allowed()`
- `resources_list()` L191 → `resources()`
- `templates_list()` L195 → `allowed()`
- `resources_read()` L200 → `allowed()`, `notes_read()`, `resources()`, `Failed`, `Wrong`

### `app/mcp/shared.py`

- `tz()` L16 → `zone()`
- `day()` L20 → `now()`, `Failed`
- `moment()` L30 → `Failed`, `zone()`
- `near()` L39 → `zone()`
- `short()` L48
- `cut()` L53
- `Words` L58
- `.__init__()` L61
- `.handle_starttag()` L65
- `.handle_endtag()` L70
- `.handle_data()` L73
- `words()` L78 → `Words`
- `journal_place()` L85 → `journal_folder()`, `locate()`
- `open_to()` L90 → `journal_place()`, `locate()`, `Failed`, `place_path()`
- `may_see()` L107 → `open_to()`

### `app/mcp/tools_plan.py`

- `event()` L18 → `near()`, `short()`
- `events_between()` L24 → `get()`, `tz()`, `is_birthdays()`
- `calendar_events()` L31 → `day()`, `events_between()`, `tz()`, `event()`
- `calendar_free_time()` L42 → `day()`, `Failed`, `moment()`, `events_between()`, `now()`, `zone()`, `near()`, `tz()`
- `calendar_get_ready()` L63 → `get()`, `tz()`, `may_see()`, `event()`
- `when()` L77 → `day()`, `moment()`
- `calendar_add()` L90 → `when()`, `get()`, `day()`, `tz()`, `Failed`, `post()`, `short()`
- `calendar_change()` L103 → `get()`, `tz()`, `Failed`, `moment()`, `near()`, `when()`, `post()`
- `calendar_plan_task()` L122 → `Failed`, `moment()`, `post()`, `tz()`, `short()`
- `task()` L132 → `near()`, `short()`
- `projects()` L136 → `get()`
- `tasks_list()` L142 → `projects()`, `named_project()`, `get()`, `task()`, `day()`, `tz()`
- `named_project()` L156 → `Failed`
- `tasks_search()` L164 → `projects()`, `get()`, `task()`
- `tasks_add()` L171 → `projects()`, `Failed`, `named_project()`, `due_at()`, `post()`, `task()`
- `due_at()` L181 → `day()`, `moment()`
- `tasks_change()` L188 → `Failed`, `due_at()`, `post()`
- `person()` L199 → `short()`
- `contacts_search()` L204 → `get()`, `tz()`
- `contacts_person()` L210 → `get()`, `person()`, `short()`, `tz()`
- `contacts_birthdays()` L226 → `get()`, `tz()`
- `linkable()` L235 → `Failed`, `may_see()`
- `links_of()` L247 → `linkable()`, `get()`
- `end()` L259 → `get()`, `projects()`, `Failed`, `tz()`
- `links_add()` L283 → `linkable()`, `post()`, `end()`
- `links_remove()` L290 → `post()`
- `clock_alarms()` L297 → `clock_get()`, `short()`
- `clock_add_alarm()` L303 → `Failed`, `clock_get()`, `clock_set()`, `now_ms()`
- `now_ms()` L315

### `app/mcp/tools_read.py`

- `note()` L15 → `open_to()`, `vault_list()`, `Failed`
- `notes_search()` L23 → `vault_list()`, `get()`, `may_see()`
- `notes_list()` L34 → `vault_list()`, `open_to()`, `Failed`, `get()`, `may_see()`
- `notes_read()` L47 → `get()`, `note()`, `cut()`
- `notes_new()` L53 → `post()`, `short()`, `note()`
- `notes_append()` L58 → `get()`, `note()`, `post()`, `short()`
- `journal_entries()` L66 → `day()`, `sections()`, `cut()`
- `journal_search()` L75 → `get()`
- `files_list()` L82 → `open_to()`, `get()`, `may_see()`
- `files_search()` L92 → `get()`, `may_see()`
- `files_read()` L97 → `get()`, `open_to()`, `cut()`
- `files_new()` L103 → `open_to()`, `good_name()`, `Failed`, `post()`, `short()`
- `documents_search()` L113 → `get()`, `short()`
- `documents_read()` L119 → `get()`, `cut()`, `short()`, `tz()`
- `mail_ref()` L126
- `mail_open()` L130 → `Failed`
- `letter()` L137 → `short()`, `mail_ref()`
- `one_account()` L141 → `get()`, `Failed`
- `mail_list()` L154 → `one_account()`, `get()`, `Failed`, `letter()`
- `mail_search()` L166 → `get()`, `tz()`, `letter()`
- `mail_read()` L171 → `mail_open()`, `get()`, `cut()`, `short()`
- `mail_draft()` L184 → `one_account()`, `post()`
- `mail_mark()` L192 → `mail_open()`, `post()`
- `news_articles()` L205 → `Failed`, `get()`, `near()`, `short()`
- `news_read()` L213 → `ask()`, `cut()`, `words()`
- `news_mark()` L218 → `post()`
- `news_follow()` L227 → `post()`

### `app/mcp/tools_rest.py`

- `photos_search()` L17 → `Failed`, `post()`, `near()`, `short()`
- `photos_look()` L25 → `picture()`, `Failed`
- `library()` L34 → `get()`, `Failed`
- `music_search()` L42 → `library()`, `short()`
- `music_playlists()` L52 → `get()`, `library()`
- `music_make_playlist()` L57 → `library()`, `Failed`, `post()`, `short()`
- `film()` L67 → `short()`
- `media_going_on()` L73 → `get()`, `film()`, `short()`
- `media_search()` L92 → `get()`, `film()`, `short()`
- `can()` L111
- `home_devices()` L119 → `get()`, `Failed`, `short()`, `can()`
- `home_do()` L131 → `get()`, `Failed`, `can()`, `post()`
- `machine_status()` L144 → `get()`
- `machine_apps()` L150 → `get()`, `short()`
- `machine_notifications()` L157 → `get()`, `short()`
- `you_time()` L164 → `get()`, `day()`
- `you_look_back()` L176 → `day()`, `parts()`
- `moment()` L181 → `near()`
- `you_places()` L186 → `get()`, `day()`, `short()`, `tz()`, `moment()`
- `you_year()` L193 → `parts()`
- `parts()` L197 → `get()`, `tz()`
- `today()` L211 → `near()`, `tz()`, `moment_now()`, `day()`, `get()`, `unread()`
- `moment_now()` L225 → `now()`
- `unread()` L230 → `get()`, `tz()`, `short()`
- `search_everything()` L236 → `get()`, `tz()`, `may_see()`

### `app/musictags.py`

- `read_tags()` L36 → `_mp3()`, `_flac()`, `_ogg()`, `_mp4()`, `_wav()`, `_tidy()`
- `read_cover()` L58 → `_id3()`, `_flac()`, `_ogg()`, `_mp4()`
- `read_comment()` L76 → `_id3()`
- `read_lyrics()` L84 → `_id3()`, `_flac()`, `_ogg()`, `_mp4()`
- `_number()` L106
- `_genre()` L112
- `_tidy()` L123 → `_number()`, `_genre()`
- `_syncsafe()` L168
- `_unsync()` L172
- `_id3_text()` L176
- `_id3_split_desc()` L196
- `_id3_decode()` L207
- `_id3()` L212 → `_syncsafe()`, `_unsync()`, `_id3_split_desc()`, `_image_mime()`, `_id3_decode()`, `_sylt()`, `_id3_text()`
- `_sylt()` L327 → `_id3_split_desc()`, `_id3_decode()`
- `_image_mime()` L343
- `_mp3()` L365 → `_id3()`, `_mp3_length()`
- `_mp3_length()` L388
- `_vorbis_comments()` L421 → `_flac_picture()`
- `_flac_picture()` L458 → `_image_mime()`
- `_pick_cover()` L470
- `_flac()` L476 → `_vorbis_comments()`, `_flac_picture()`, `_pick_cover()`
- `_ogg_packets()` L513
- `_ogg()` L530 → `_ogg_packets()`, `_vorbis_comments()`, `_pick_cover()`
- `_atoms()` L563
- `_mp4()` L586 → `_atoms()`, `_mp4_items()`
- `_mp4_items()` L621 → `_atoms()`, `_image_mime()`
- `_wav()` L665

### `app/routes/books.py`

- `books()` L23 → `books_dir()`, `books_list()`, `books_abs_items()`, `books_abs_match()`, `books_state()`
- `status()` L47 → `pods_status()`
- `book()` L51 → `book_path()`
- `picture()` L59
- `cover()` L64 → `abs_open()`, `write_private()`, `picture()`, `book()`, `book_key()`, `epub_book()`, `epub_resource()`
- `file()` L95 → `book()`
- `info()` L102 → `book()`, `books_state()`, `abs_json()`, `epub_book()`
- `section()` L130 → `book()`, `epub_section()`
- `resource()` L145 → `book()`, `epub_resource()`, `picture()`
- `text()` L157 → `book()`, `book_key()`
- `connect()` L169 → `pods_connect()`
- `book_posted()` L178 → `book_path()`
- `progress()` L187 → `book_posted()`, `books_save_state()`, `abs_conn()`
- `save_cover()` L206 → `book_posted()`, `write_private()`, `book_key()`
- `save_text()` L224 → `book_posted()`, `write_private()`, `book_key()`

### `app/routes/calendar.py`

- `status()` L23 → `calendar_status()`
- `events()` L29 → `calendar_events()`
- `find()` L35 → `calendar_find_uid()`
- `planned()` L43 → `plans()`
- `to_do()` L50 → `todo()`
- `when_to_leave()` L56 → `leave()`
- `get_ready()` L70 → `ready()`
- `event()` L76 → `named_zone()`

### `app/routes/car.py`

- `places()` L11 → `car_places()`
- `set_places()` L16 → `car_places_set()`
- `synced()` L20 → `clock_get()`, `clock_set()`, `get()`, `post()`
- `read()` L22 → `clock_get()`
- `write()` L25 → `clock_set()`
- `standby()` L37 → `standby_where()`

### `app/routes/contacts.py`

- `address_book()` L22
- `asking()` L25
- `monica()` L39 → `contacts_status()`, `monica_error()`
- `asking()` L42 → `contacts_status()`, `monica_error()`
- `status()` L53 → `contacts_status()`
- `cards_status()` L59 → `carddav_status()`
- `cards()` L65 → `carddav_state()`, `card_public()`
- `card()` L72 → `card_detail()`
- `card_photo()` L80 → `card_by_id()`, `vcard_props()`
- `people()` L101 → `contacts_list()`
- `person()` L108 → `contact_detail()`
- `with_you()` L115 → `together()`
- `connect()` L131 → `contacts_connect()`
- `card_change()` L138 → `card_write()`
- `monica_change()` L154 → `contacts_write()`, `contacts_status()`, `monica_error()`

### `app/routes/documents.py`

- `stream()` L26 → `paperless_open()`, `content_type()`, `attachment()`
- `document()` L43
- `status()` L54 → `documents_status()`
- `local()` L60 → `documents_local()`
- `documents()` L66 → `documents_query()`, `paperless_json()`
- `meta()` L72 → `paperless_all()`
- `trash()` L82 → `documents_trash()`
- `change()` L90 → `documents_change()`
- `doc()` L109 → `document()`, `paperless_json()`
- `dates_in()` L117 → `document()`, `named_zone()`, `document_deadlines()`
- `metadata()` L127 → `document()`, `paperless_json()`
- `thumb()` L135 → `document()`, `stream()`
- `preview()` L143 → `document()`, `stream()`
- `download()` L151 → `document()`, `stream()`
- `upload()` L158 → `good_name()`, `paperless_post_file()`
- `upload_path()` L173 → `locate()`, `paperless_post_file()`
- `save()` L184 → `locate()`, `good_name()`, `unique_name()`, `paperless_open()`, `place_path()`

### `app/routes/files.py`

- `changes_files()` L30
- `changing()` L33
- `in_trash()` L39
- `root_refused()` L43 → `terminal_enabled()`
- `root_change()` L54 → `root_refused()`, `root_request()`
- `folder()` L67 → `places_on()`, `place_host()`, `locate()`, `list_folder()`, `share_paths()`, `place_path()`, `root_writes()`, `terminal_enabled()`
- `trash()` L98 → `trash_items()`
- `search()` L103 → `search_files()`
- `transfers()` L108
- `folder_zip()` L115 → `locate()`
- `text()` L123 → `locate()`, `place_path()`, `root_writes()`
- `raw()` L139 → `locate()`
- `shared_file()` L147 → `share_file()`
- `share()` L159 → `locate()`, `shares()`, `place_path()`, `write_private()`
- `unshare()` L181 → `locate()`, `place_path()`, `shares()`, `write_private()`
- `save_text()` L198 → `locate()`, `is_top()`, `in_trash()`, `place_path()`, `root_change()`
- `mkdir()` L229 → `locate()`, `good_name()`, `in_trash()`, `place_path()`, `root_change()`
- `rename()` L244 → `locate()`, `good_name()`, `is_kept()`, `in_trash()`, `place_path()`, `root_change()`, `links_moved()`
- `delete()` L261 → `locate()`, `is_kept()`, `in_trash()`, `place_path()`, `root_refused()`, `to_trash()`, `root_change()`
- `move_or_copy()` L282 → `locate()`, `in_trash()`, `is_kept()`, `place_path()`, `root_change()`, `transfer()`
- `move()` L305 → `move_or_copy()`
- `copy()` L311 → `move_or_copy()`
- `out_of_trash()` L315 → `trash_slot()`, `locate()`, `unique_name()`, `root_change()`
- `restore()` L353 → `out_of_trash()`
- `empty_trash()` L359 → `trash_items()`, `out_of_trash()`
- `upload()` L365 → `locate()`, `good_name()`, `unique_name()`, `place_path()`

### `app/routes/gallery.py`

- `stream()` L24 → `immich_open()`, `content_type()`, `attachment()`
- `asset()` L44
- `status()` L54 → `gallery_status()`
- `buckets()` L60 → `gallery_query()`, `immich_json()`
- `bucket()` L66 → `gallery_query()`, `immich_json()`
- `albums()` L75 → `immich_json()`
- `people()` L81 → `immich_json()`
- `memories()` L93 → `immich_json()`
- `markers()` L106 → `immich_json()`
- `cities()` L113 → `immich_json()`
- `local()` L120 → `gallery_local()`
- `local_thumb()` L127 → `media_root()`, `locate()`, `exif_thumbnail()`
- `faces()` L141 → `asset()`, `immich_json()`
- `album_zip_info()` L152 → `asset()`, `immich_json()`
- `album_zip()` L161 → `asset()`, `immich_json()`, `immich_open()`
- `asset_info()` L182 → `asset()`, `immich_json()`
- `albums_of()` L190 → `asset()`, `immich_json()`
- `album()` L198 → `asset()`, `immich_json()`
- `person()` L206 → `asset()`, `immich_json()`
- `thumb()` L214 → `asset()`, `gallery_query()`, `stream()`
- `face()` L223 → `asset()`, `stream()`
- `video()` L231 → `asset()`, `stream()`
- `original()` L239 → `asset()`, `stream()`
- `search()` L247 → `immich_json()`, `gallery_asset_lite()`
- `change()` L265 → `immich_open()`, `immich_json()`

### `app/routes/hass.py`

- `home()` L16
- `asking()` L19
- `status()` L40 → `hass_status()`
- `connect()` L45 → `hass_connect()`
- `everything()` L54 → `hass_home()`
- `do()` L60 → `hass_do()`
- `by_calendar()` L66 → `rules()`
- `by_calendar_change()` L73 → `change()`
- `camera()` L80 → `hass_picture()`, `content_type()`
- `set_up()` L90 → `setup()`
- `all_brands()` L96 → `brands()`
- `add()` L102 → `add_start()`, `add_cancel()`, `add_step()`
- `changes()` L116 → `change()`
- `history()` L122 → `hass_history()`
- `automation()` L128 → `automation_open()`

### `app/routes/home.py`

- `healthz()` L25
- `page()` L30
- `page_by_name()` L35
- `static()` L40
- `wallpaper()` L45 → `selected_wallpaper_id()`, `wallpaper_path()`
- `dock_icon()` L56 → `unhash()`, `dock_icon_path()`
- `apps()` L65 → `installed_apps()`, `placed()`, `app_status()`, `read_env_file()`, `display_name()`, `search_url()`, `dock_pins()`, `app_folders()`, `admin_left()`, `load_settings()`, +4
- `app_icon_image()` L89 → `app_icon()`
- `widgets()` L98 → `selected_widgets()`, `widget_data()`
- `frame()` L103 → `installed_apps()`, `frame_answer()`
- `updates()` L112 → `image_updates()`
- `notifications()` L118 → `load_settings()`, `named_zone()`, `save_settings()`, `load_notifications()`
- `notifications_change()` L128 → `update_notifications()`

### `app/routes/iptv.py`

- `settings()` L17 → `iptv_settings()`
- `channels()` L22 → `iptv_channels()`, `iptv_via()`
- `via()` L30 → `iptv_sign()`, `iptv_fetch()`, `iptv_rewrite()`
- `playlists()` L84 → `iptv_save()`, `iptv_settings()`, `iptv_channels()`
- `favorite()` L100 → `iptv_settings()`, `iptv_save()`

### `app/routes/jobs.py`

- `action()` L12 → `load_actions()`, `validate_action()`, `needs_admin()`, `queue_action()`
- `jobs()` L27 → `recent_jobs()`
- `job()` L32 → `read_job()`
- `maintenance()` L38 → `maint_status()`
- `maintenance_log()` L43 → `maint_logs()`, `maint_result()`
- `maintenance_schedule()` L59 → `set_maint_schedule()`

### `app/routes/journal.py`

- `everything()` L13 → `journal()`
- `in_numbers()` L18 → `numbers()`
- `search()` L28 → `journal_search()`
- `folder()` L33 → `journal_start()`, `journal_choose()`
- `named()` L42 → `good_name()`
- `part()` L48 → `named()`, `good_lock()`, `journal_part()`
- `relock()` L60 → `named()`, `good_lock()`, `journal_lock()`, `journal_relock()`
- `sealed()` L71 → `journal_sealed()`

### `app/routes/links.py`

- `links()` L11 → `links_of()`
- `every()` L19 → `load()`
- `change()` L24 → `link_add()`, `link_remove()`, `links_unmatch()`
- `message_id()` L43 → `mail_id()`
- `mail()` L52 → `mail_where()`

### `app/routes/lookback.py`

- `asked()` L12
- `part()` L25 → `lookback()`, `asked()`
- `a_year()` L33 → `year()`, `asked()`

### `app/routes/mail.py`

- `mail()` L22
- `asking()` L25
- `opened()` L33 → `Message`, `raw_message()`
- `picked()` L38
- `account_list()` L45 → `account_public()`, `accounts()`
- `folder_list()` L51 → `folders()`
- `message_list()` L57 → `messages()`
- `message()` L63 → `opened()`
- `message_html()` L69 → `opened()`
- `message_file()` L82 → `opened()`
- `about()` L97 → `mail_about()`, `named_zone()`, `opened()`
- `to_documents()` L104 → `file_to_documents()`, `Message`, `raw_message()`
- `seen()` L112 → `mark()`, `picked()`
- `star()` L119 → `mark()`, `picked()`
- `pin_message()` L126 → `pin()`, `picked()`
- `move_messages()` L133 → `move()`, `picked()`
- `delete_messages()` L140 → `delete()`, `picked()`
- `send_message()` L147 → `send()`, `drop()`
- `save_draft()` L158 → `save()`
- `drop_draft()` L164 → `drop()`
- `add_account()` L171 → `connect()`
- `remove_account()` L177 → `disconnect()`

### `app/routes/mcp.py`

- `server()` L15 → `whose()`, `answer()`
- `every_app()` L37 → `server()`
- `one_app()` L42 → `server()`
- `only_post()` L48
- `told()` L52 → `listed()`, `logged()`
- `everything()` L58 → `told()`
- `new_key()` L63 → `make()`, `told()`
- `remove_key()` L72 → `remove()`, `told()`

### `app/routes/music.py`

- `navidrome()` L20 → `navidrome_sync()`, `music_plays()`, `music_counts()`, `music_favorites()`
- `library()` L28 → `music_library()`, `music_plays()`, `music_counts()`, `music_favorites()`
- `track()` L39 → `music_track()`
- `playlist()` L45 → `locate()`, `music_library()`, `music_dir()`, `music_playlist()`, `music_track()`
- `song_file()` L57 → `music_item()`
- `cover()` L63 → `song_file()`, `music_cover()`
- `lyrics()` L74 → `song_file()`, `music_lyrics()`
- `now_playing()` L81 → `music_item()`, `music_played()`, `navidrome_scrobble()`
- `played()` L92 → `now_playing()`
- `playing()` L97 → `now_playing()`
- `played_list()` L102 → `music_played_list()`
- `favorite()` L112 → `music_item()`, `music_favorite()`
- `playlist_file()` L120 → `locate()`
- `playlists()` L131 → `music_dir()`, `music_library()`, `playlist_file()`, `to_trash()`, `good_name()`, `write_playlist()`, `music_playlist()`

### `app/routes/news.py`

- `news()` L17 → `said()`
- `asking()` L20 → `said()`
- `number()` L41
- `status()` L48 → `news_status()`
- `connect()` L53 → `news_connect()`
- `feeds()` L62 → `news_feeds()`
- `entries()` L68 → `news_entries()`, `number()`
- `page()` L74 → `news_page()`, `number()`
- `picture()` L84 → `news_picture()`, `content_type()`
- `icon()` L94 → `news_icon()`, `number()`
- `change()` L103 → `number()`, `ask()`, `news_star()`, `news_read_all()`, `news_add()`
- `import_opml()` L139 → `ask()`

### `app/routes/notes.py`

- `changes_notes()` L13
- `changing()` L16
- `vaults()` L23 → `load_settings()`, `vault_list()`, `default_vault()`
- `index()` L32 → `vault_index()`
- `search()` L38 → `vault_search()`
- `rename()` L44 → `vault_rename()`
- `list_note()` L54 → `vault_list_note()`
- `choose_vault()` L64 → `load_settings()`, `locate()`, `good_name()`, `place_path()`, `save_settings()`, `vault_list()`

### `app/routes/places.py`

- `viewer()` L14 → `named_zone()`
- `everything()` L19 → `dawarich()`, `refresh()`, `places_all()`, `asked()`, `viewer()`
- `one_day()` L31 → `day()`, `asked()`, `viewer()`
- `one()` L37 → `place()`, `asked()`, `viewer()`
- `events()` L43 → `events_at()`, `asked()`
- `changed()` L49 → `merge()`, `links_became()`, `change()`
- `status()` L66 → `install_setting()`, `dawarich_status()`
- `connect()` L71 → `dawarich_connect()`

### `app/routes/podcasts.py`

- `status()` L24 → `pods_status()`
- `library()` L29 → `pods_status()`, `abs_library()`, `abs_error()`, `pods_local_library()`
- `item()` L39 → `abs_item()`, `abs_error()`, `pods_local_item()`
- `cover()` L51 → `pods_cover()`
- `file()` L63 → `pods_local_file()`
- `sound()` L71 → `abs_open()`, `content_type()`
- `search()` L92 → `pods_text()`, `abs_json()`, `abs_error()`
- `feed()` L108 → `abs_feed_episodes()`, `abs_error()`
- `Show` L121
- `.__init__()` L124
- `.num()` L130
- `change()` L135 → `abs_error()`
- `changing()` L139 → `Show`, `abs_error()`
- `connect()` L158 → `pods_connect()`
- `play()` L167 → `abs_play()`, `pods_local_play()`
- `where_you_are()` L171 → `abs_sync()`, `pods_local()`, `pods_local_file()`, `pods_progress_set()`
- `sync()` L184 → `where_you_are()`
- `close()` L190 → `where_you_are()`
- `played()` L196 → `abs_json()`, `pods_local()`, `pods_progress_set()`
- `hide()` L210 → `abs_json()`, `pods_local()`, `pods_progress_set()`
- `subscribe()` L224 → `abs_subscribe()`
- `check_new()` L236 → `abs_json()`
- `download()` L245 → `abs_download()`

### `app/routes/radio.py`

- `stations()` L19 → `radio_logos_soon()`, `radio_listed()`
- `station()` L26 → `radio_stations()`, `radio_logo_file()`, `check()`, `stream()`
- `check()` L48 → `radio_open()`, `iptv_via()`
- `stream()` L63 → `radio_title()`, `radio_open()`, `iptv_via()`
- `change_stations()` L116 → `radio_stations()`, `radio_save()`, `radio_logo_forget()`, `radio_listed()`, `radio_logos_soon()`, `radio_parse()`, `locate()`, `radio_url()`, `radio_add()`

### `app/routes/search.py`

- `search()` L12 → `inside()`

### `app/routes/session.py`

- `session()` L12
- `login()` L17 → `try_password()`, `forget_failures()`, `session_id()`, `new_session()`
- `logout()` L38 → `revoke()`
- `change_password()` L46 → `try_password()`, `hash_password()`, `save_settings()`, `admin_only_for()`, `new_session()`
- `set_admin()` L66 → `try_password()`, `admin_switch()`, `close_terminals()`, `admin_left()`

### `app/routes/settings.py`

- `settings()` L29 → `read_env_file()`, `display_name()`, `search_url()`, `selected_wallpaper_id()`, `wallpaper_options()`, `birthdays_on()`, `leave_by()`, `alert_settings()`, `note_state()`, `installed_apps()`, +7
- `update_settings()` L60 → `app_order()`, `widget_catalog()`, `valid_search_url()`, `valid_note_settings()`, `valid_alerts()`, `alert_settings()`, `wallpaper_path()`, `placements()`, `save_settings()`, `birthdays_changed()`, +3
- `alert_mail()` L181 → `send_notes()`

### `app/routes/tasks.py`

- `status()` L17 → `tasks_status()`
- `tasks()` L23 → `tasks_read()`
- `change()` L29 → `tasks_write()`

### `app/routes/terminal.py`

- `terminal()` L19 → `terminal_enabled()`, `terminal_sessions()`
- `open_terminal()` L24 → `terminal_enabled()`, `locate()`, `place_host()`, `write_private()`
- `connect()` L56 → `terminal_folder()`, `TerminalRelay`
- `paste_picture()` L76 → `terminal_enabled()`, `terminal_folder()`, `place_host()`, `picture_type()`, `keep_picture()`
- `close()` L101 → `terminal_folder()`, `terminal_append()`

### `app/routes/time_spent.py`

- `answered()` L12
- `time_spent()` L22 → `prefs()`, `spent()`, `answered()`
- `plays()` L28 → `played()`, `answered()`
- `worth_knowing()` L33 → `advice()`, `answered()`
- `beat()` L38 → `told()`, `answered()`
- `settings()` L43 → `change()`, `answered()`
- `clear()` L48 → `forget()`, `answered()`

### `app/routes/today.py`

- `part()` L12 → `today()`

### `app/routes/videos.py`

- `jellyfin()` L16 → `videos_status()`, `jf_error()`
- `asking()` L19 → `videos_status()`, `jf_error()`
- `status()` L32 → `videos_status()`
- `local()` L37 → `videos_local()`
- `home()` L43 → `jf_home()`
- `library()` L49 → `jf_library()`
- `item()` L57 → `jf_detail()`
- `search()` L65 → `jf_search()`
- `stream()` L70 → `jf_open()`, `content_type()`
- `image()` L92 → `jf_open()`
- `connect()` L125 → `videos_connect()`
- `progress()` L133 → `videos_progress_set()`, `jf_error()`

### `app/server.py`

- `Server` L50
- `main()` L57 → `cpu_usage()`, `load_settings()`, `save_settings()`, `Watcher`, `start_notes_mail()`, `start_alerts()`, `start_house()`, `Server`, `migrate_settings()`

### `app/static/ai.js`

- `aiPost()` L10
- `aiAddress()` L11
- `aiKnow()` L17
- `aiRow()` L22 → `aiPost()`, `aiKnow()`, `aiNew()`
- `aiNew()` L53 → `aiPost()`, `aiKnow()`, `aiShow()`
- `aiCopy()` L77
- `aiShow()` L84 → `aiAddress()`, `aiCopy()`

### `app/static/bigui.js`

- `bigOn()` L48
- `bigShow()` L51
- `bigBuild()` L71
- `bigNowEntry()` L89
- `bigHasSong()` L90
- `bigOpen()` L91 → `bigViewerClose()`, `bigLiveClose()`, `bigRail()`, `bigHasSong()`, `bigNowEntry()`, `bigDraw()`, `bigBuild()`, `bigShow()`
- `bigOpenPage()` L112 → `bigOpen()`, `bigOn()`, `bigPush()`
- `bigClose()` L117 → `bigHide()`, `bigViewerClose()`, `bigLiveClose()`
- `bigBack()` L129 → `bigOn()`, `bigLiveClose()`, `bigViewerClose()`, `bigDraw()`, `bigClose()`
- `bigRemember()` L141
- `bigPush()` L147 → `bigRemember()`, `bigDraw()`
- `bigRail()` L155 → `bigTick()`
- `bigTick()` L170 → `bigOn()`, `bigMini()`, `bigNowUpdate()`
- `bigDraw()` L180 → `bigHeadBack()`, `bigContent()`, `bigMini()`, `bigNowUpdate()`
- `bigContent()` L249 → `bigNowPage()`, `bigHero()`, `bigSection()`
- `bigSection()` L275 → `bigRow()`, `bigTile()`
- `bigPress()` L294 → `bigOn()`, `bigOpenPage()`, `bigPush()`
- `bigBar()` L302
- `bigArt()` L310
- `bigRow()` L314 → `bigRowButton()`
- `bigRowButton()` L322 → `bigPress()`, `bigArt()`, `bigBar()`
- `bigTile()` L330 → `bigArt()`, `bigBar()`, `bigPress()`
- `bigMini()` L338
- `bigListen()` L369 → `bigClose()`, `bigNowEntry()`, `bigNowUpdate()`, `bigOn()`, `bigBuild()`, `bigShow()`, `bigRail()`, `bigRemember()`, `bigDraw()`
- `bigNowPage()` L389 → `bigNowSeekBar()`, `bigNowFav()`
- `bigNowSeek()` L435 → `bigNowLength()`, `bigNowUpdate()`
- `bigNowSkip()` L441 → `bigNowLength()`, `bigNowUpdate()`
- `bigLyricsDraw()` L471 → `bigLyricsFollow()`
- `bigNowUpdate()` L519 → `bigLyricsLoad()`, `bigLyricsDraw()`
- `bigViewerOpen()` L581 → `bigViewerZoom()`, `bigViewerStep()`, `bigViewerPlace()`, `bigViewerShow()`
- `bigViewerStep()` L636 → `bigViewerShow()`, `bigViewerZoom()`
- `bigViewerZoom()` L646 → `bigViewerPlace()`
- `bigViewerClose()` L664
- `bigKeys()` L675 → `bigLiveBanner()`, `bigLiveStep()`, `bigLiveResume()`, `bigNowSkip()`, `bigViewerStep()`
- `bigCount()` L699
- `bigListItem()` L704 → `bigCount()`, `bigPlaylistPage()`
- `bigMusicRecent()` L721 → `bigAlbumItem()`, `bigListItem()`, `bigStationItem()`
- `bigMusicRoot()` L725 → `bigMusicReady()`, `bigCount()`, `bigHasSong()`, `bigListen()`, `bigMusicRecent()`, `bigArtistPage()`
- `bigSongs()` L745 → `bigListen()`
- `bigPlayButtons()` L755 → `bigListen()`
- `bigAlbumPage()` L760 → `bigPlayButtons()`, `bigSongs()`
- `bigPlaylistPage()` L764 → `bigCount()`, `bigPlayButtons()`, `bigSongs()`
- `bigArtistPage()` L768 → `bigCount()`, `bigListen()`, `bigSongs()`
- `bigPodsRoot()` L800 → `bigPodsReady()`, `bigPodContinue()`, `bigEpisode()`
- `bigEpisode()` L813 → `bigListen()`
- `bigPodPage()` L821 → `bigListen()`, `bigCount()`, `bigEpisode()`
- `bigVideoItem()` L840 → `bigPlayVideo()`, `bigVideoPage()`
- `bigPhoneFace()` L1027
- `bigPhoneType()` L1035
- `bigPhoneCall()` L1037 → `bigDraw()`
- `bigPhoneRoot()` L1053 → `bigPhoneCall()`, `bigPhoneFace()`, `bigPhoneType()`, `bigPhoneWhen()`, `bigPhoneNumber()`, `bigPhonePerson()`, `bigPhoneContacts()`
- `bigPhoneContacts()` L1075 → `bigPhoneType()`, `bigPhoneFace()`, `bigPhonePerson()`
- `bigPhonePerson()` L1089 → `bigPhoneFace()`, `bigPhoneCall()`, `bigPhoneType()`
- `bigPhoneNumber()` L1098 → `bigPhoneFace()`, `bigPhoneCall()`
- `bigChannelItem()` L1168 → `bigChannelArt()`, `bigLivePlay()`
- `bigLivePlay()` L1190 → `bigOn()`, `bigOpen()`, `bigLiveStep()`, `bigLiveBanner()`, `bigLiveResume()`, `bigLiveTune()`
- `bigLiveTune()` L1256 → `bigLiveFavShow()`, `bigLiveDrop()`, `bigChannelArt()`, `bigLiveBanner()`
- `bigLiveStep()` L1292 → `bigLiveTune()`
- `bigLiveBanner()` L1300
- `bigLiveClose()` L1308 → `bigLiveDrop()`
- … and 38 less-connected functions

### `app/static/books.js`

- `bkGet()` L37
- `bkPost()` L44
- `bkSavePrefs()` L51
- `openBooks()` L55 → `bkBuild()`, `bkLoad()`
- `bkBuild()` L69 → `bkRender()`, `bkSaveNow()`, `bkCloseBook()`, `bkResizeSoon()`, `bkRenderSide()`
- `bkLoad()` L94 → `bkCoversSoon()`, `bkGet()`, `bkRender()`, `bkRenderSide()`
- `bkRenderSide()` L112 → `bkRender()`
- `bkConnectPage()` L138 → `bkLoad()`, `bkPost()`
- `bkRender()` L193 → `bkConnectPage()`, `bkGrid()`
- `bkCover()` L230 → `bkCoverImg()`
- `bkCoverImg()` L240
- `bkGrid()` L247 → `bkCover()`, `bkOpenBook()`
- `bkHero()` L258 → `bkCover()`, `bkOpenBook()`
- `bkCoversSoon()` L269 → `bkDrawCover()`, `bkPost()`, `bkCoverImg()`
- `bkPdfOpen()` L289
- `bkDrawCover()` L295 → `bkPdfOpen()`
- `bkOpenBook()` L318 → `bkById()`, `bkSaveNow()`, `bkCloseBook()`, `bkGet()`, `bkSmallScreen()`, `bkReaderBuild()`, `bkPdfOpen()`, `bkPdfText()`, `bkLayout()`
- `bkCloseBook()` L361 → `bkSaveNow()`, `bkLoad()`
- `bkReaderBuild()` L376 → `bkCloseBook()`, `bkContents()`, `bkSetView()`, `bkSetRtl()`, `bkFont()`, `bkCountText()`, `bkGo()`, `bkTurn()`, `bkPointer()`, `bkResizeSoon()`
- `bkSetRtl()` L417 → `bkSavePrefs()`, `bkDirMark()`, `bkShow()`
- `bkDirMark()` L428
- `bkSetView()` L441 → `bkPosExact()`, `bkPdfText()`, `bkSavePrefs()`, `bkLayout()`, `bkSaveSoon()`
- `bkFont()` L455 → `bkPosExact()`, `bkSavePrefs()`, `bkLayout()`
- `bkResizeSoon()` L468 → `bkLayout()`, `bkPosExact()`
- `bkSmallScreen()` L482
- `bkMeasureBox()` L486 → `bkSmallScreen()`
- `bkLayout()` L507 → `bkMeasureBox()`, `bkDirMark()`, `bkShow()`, `bkStart()`, `bkSections()`, `bkFlow()`
- `bkStart()` L533
- `bkSectionHtml()` L566 → `bkGet()`
- `bkFlowEl()` L575
- `bkPlace()` L582 → `bkFlowEl()`, `bkSectionHtml()`
- `bkFlow()` L599 → `bkPosSection()`, `bkPlace()`, `bkColumns()`, `bkColumnOf()`, `bkRecount()`, `bkShow()`, `bkStart()`, `bkFootUpdate()`, `bkPosNow()`
- `bkPosSection()` L648
- `bkTextNodes()` L664
- `bkColOfRect()` L675
- `bkColumnOf()` L681 → `bkPlace()`, `bkColOfRect()`, `bkTextNodes()`
- `bkOffsetOf()` L704 → `bkPlace()`, `bkTextNodes()`, `bkColOfRect()`
- `bkWhere()` L728
- `bkPosExact()` L735 → `bkWhere()`, `bkOffsetOf()`, `bkPosNow()`
- `bkPosNow()` L747 → `bkWhere()`
- `bkFace()` L764 → `bkPdfFace()`, `bkWhere()`, `bkFlowEl()`, `bkSectionHtml()`
- `bkPdfFace()` L789 → `bkPdfDraw()`
- `bkPdfDraw()` L802
- `bkShow()` L836 → `bkStart()`, `bkFace()`, `bkFootUpdate()`, `bkSaveSoon()`, `bkPdfDraw()`
- `bkCountText()` L857
- `bkFootUpdate()` L863 → `bkCountText()`
- `bkGo()` L875 → `bkStart()`, `bkShow()`, `bkTurn()`
- `bkTurn()` L887 → `bkCurlAuto()`, `bkSlideAuto()`
- `bkCurlStart()` L948 → `bkFace()`
- `bkCurlDraw()` L987 → `bkShade()`, `bkFold()`, `bkPoly()`
- `bkCurlAnimate()` L1024 → `bkCurlDraw()`
- `bkCurlAuto()` L1037 → `bkCurlStart()`, `bkCurlRetarget()`, `bkCurlDraw()`, `bkCurlAnimate()`, `bkCurlEnd()`
- `bkCurlEnd()` L1075 → `bkShow()`
- `bkSlideAuto()` L1083 → `bkFace()`, `bkShow()`
- `bkPointer()` L1104 → `bkMx()`, `bkCurlStart()`, `bkLocal()`, `bkCurlDraw()`, `bkSlideStart()`, `bkSlideMove()`, `bkTurn()`, `bkCurlAnimate()`, `bkCurlEnd()`, `bkSlideEnd()`, +1
- `bkGoTo()` L1285 → `bkGo()`, `bkPosSection()`, `bkColumnOf()`
- `bkFollow()` L1292 → `bkWhere()`, `bkGoTo()`
- `bkPdfText()` L1302 → `bkNoText()`, `bkGet()`, `bkPageText()`, `bkPost()`
- `bkSaveSoon()` L1385 → `bkPosExact()`, `bkSaveNow()`
- `bkSaveNow()` L1390 → `bkPosNow()`
- … and 19 less-connected functions

### `app/static/calculator/graph.js`

- `cuGraphDraw()` L19 → `cuGraphAngle()`
- `cuGraphAngle()` L36
- `cuGraphMenu()` L37
- `cuPlot()` L45
- `.draw()` L50
- `now()` L55 → `cuAxes()`
- `.look()` L77 → `.draw()`
- `.square()` L78 → `.look()`
- `cuNice()` L108
- `cuAxes()` L109 → `cuNice()`
- `cuCurve()` L126
- `cuPath()` L146
- `cuDot()` L159
- `cuAt()` L160
- `cuAsX()` L165
- `cuFunction()` L166 → `cuAsX()`, `cuGraphAngle()`
- `cuTurn()` L170 → `cuGraphAngle()`
- `cuGraphPanel()` L172 → `cuFunction()`, `cuPlot()`, `cuPath()`, `cuTurn()`, `cuCurve()`, `cuDot()`, `cuAt()`, `cuSwatch()`
- `letters()` L279
- `rows()` L318
- `cuSwatch()` L330
- `cuConicPanel()` L334 → `cuPlot()`, `cuCurve()`, `cuPath()`, `cuDot()`, `cuAt()`
- `cuRecurPanel()` L357 → `cuDot()`, `cuPlot()`
- `cuStatGraph()` L383 → `cuPlot()`, `cuCurve()`, `cuDot()`, `cuNice()`
- `cuValues()` L443
- `cuList()` L444
- `cuTestsPanel()` L445 → `cuValues()`, `cuList()`
- `cuDistsPanel()` L462 → `cuValues()`
- `cuMoneyPanel()` L478 → `cuValues()`, `cuList()`
- `cuThreePanel()` L523 → `.draw()`, `cuGraphAngle()`

### `app/static/calculator/modes.js`

- `cuChoice()` L9
- `cuButton()` L15
- `cuTable()` L16
- `cuDecimal()` L17
- `cuKept()` L19
- `cuKeptField()` L20
- `cuPanel()` L26 → `cuStorePanel()`
- `cuForm()` L31 → `cuButton()`
- `cuAnswer()` L43
- `cuBasePanel()` L48 → `cuBaseShow()`, `cuButton()`
- `cuBaseEquals()` L53 → `cuBaseShow()`
- `cuBaseShow()` L61
- `cuPickStore()` L72 → `cuKept()`, `cuPanel()`
- `cuStorePanel()` L73 → `cuKept()`, `cuButton()`, `cuChoice()`
- `cuStatData()` L96 → `cuKept()`
- `cuStat()` L108 → `cuStatData()`
- `cuStatPanel()` L115 → `cuKept()`, `cuStatData()`, `cuDecimal()`, `cuChoice()`, `cuButton()`
- `cuDistPanel()` L151 → `cuKept()`, `cuKeptField()`, `cuChoice()`, `cuForm()`, `cuAnswer()`, `cuDecimal()`, `cuTable()`
- `cuTablePanel()` L168 → `cuKept()`, `cuKeptField()`, `cuForm()`, `cuTable()`
- `cuCoefficients()` L187 → `cuKeptField()`
- `cuPowerNames()` L191
- `cuEqnPanel()` L192 → `cuKept()`, `cuCoefficients()`, `cuPowerNames()`, `cuChoice()`, `cuForm()`, `cuAnswer()`
- `cuIneqPanel()` L221 → `cuKept()`, `cuCoefficients()`, `cuPowerNames()`, `cuChoice()`, `cuForm()`
- `cuRatioPanel()` L234 → `cuKept()`, `cuKeptField()`, `cuChoice()`, `cuForm()`, `cuAnswer()`
- `cuCell()` L249
- `cuShift()` L271
- `cuSheetPanel()` L276 → `cuKept()`, `cuCell()`, `cuDecimal()`, `cuTable()`
- `cuSheetFill()` L309 → `cuButton()`, `cuKept()`, `cuShift()`

### `app/static/calculator/window.js`

- `cuPack()` L26
- `cuUnpack()` L27
- `cuSave()` L28 → `cuPack()`
- `cuLoad()` L32 → `cuUnpack()`
- `cuEnv()` L42
- `openCalculator()` L47 → `cuBuild()`, `cuDraw()`, `cuFocus()`
- `cuBuild()` L56 → `cuLoad()`, `cuDraw()`
- `cuDraw()` L73 → `cuBasic()`, `cuSci()`, `cuSave()`
- `cuFocus()` L82
- `cuPick()` L87 → `cuDraw()`, `cuFocus()`
- `cuViewMenu()` L93 → `cuMenu()`, `cuPick()`
- `cuMenu()` L94
- `cuMathNode()` L108 → `cuDress()`
- `cuMath()` L114 → `cuMathNode()`
- `cuHow()` L119
- `cuShow()` L121 → `cuHow()`, `cuMath()`
- `cuPlain()` L122 → `cuEnv()`, `cuHow()`
- `cuSaid()` L123
- `cuInsert()` L129 → `cuFresh()`, `cuCaret()`
- `cuFresh()` L140 → `cuFull()`
- `cuFull()` L149
- `cuCaret()` L150
- `cuClear()` L168 → `cuResult()`
- `cuMove()` L174 → `cuCaret()`
- `cuStep()` L184 → `cuResult()`
- `cuEntry()` L200 → `cuFresh()`, `cuResult()`, `cuStep()`
- `cuEquals()` L216 → `cuEnv()`, `cuResult()`, `cuSaid()`, `cuPlain()`, `cuSave()`
- `cuResult()` L240 → `cuEnv()`, `cuShow()`, `cuMath()`
- `cuResultWay()` L260 → `cuResult()`
- `cuHistoryMenu()` L271 → `cuMenu()`, `cuFocus()`, `cuResult()`, `cuSave()`
- `cuTool()` L276
- `cuBasic()` L280 → `cuTool()`, `cuEntry()`, `cuInsert()`
- `cuSign()` L294 → `cuFull()`, `cuResult()`
- `cuKeysTop()` L311 → `cuLayer()`, `cuMove()`, `cuClear()`, `cuMode()`, `cuStep()`, `cuInsert()`, `cuResultWay()`, `cuEng()`, `cuMemory()`
- `cuKeysLow()` L321 → `cuResultWay()`
- `cuKey()` L327 → `cuStoreIn()`, `cuLayer()`, `cuStoring()`, `cuInsert()`
- `cuLayer()` L340
- `cuSci()` L347 → `cuTool()`, `cuEntry()`, `cuKeysLow()`, `cuKeysTop()`, `cuStatus()`, `cuResult()`
- `cuMode()` L361 → `cuDraw()`, `cuFocus()`
- `cuStatus()` L362
- `cuSet()` L378 → `cuResult()`, `cuSave()`, `cuStatus()`
- `cuSetupMenu()` L379 → `cuSet()`, `cuMenu()`, `cuDraw()`
- `cuStoring()` L398 → `cuStatus()`
- `cuStore()` L399 → `cuEquals()`, `cuStoring()`
- `cuStoreIn()` L404 → `cuStoring()`, `cuSave()`, `cuPlain()`
- `cuRecall()` L410 → `cuInsert()`, `cuMenu()`, `cuPlain()`
- `cuMemory()` L411 → `cuEquals()`, `cuSave()`, `cuStatus()`, `cuPlain()`
- `cuEng()` L420 → `cuResultWay()`
- `cuFactors()` L421 → `cuEquals()`, `cuResultWay()`, `cuSaid()`
- `cuReset()` L426 → `cuMenu()`, `cuSet()`, `cuDraw()`, `cuFocus()`
- `cuPut()` L434 → `cuInsert()`
- `cuConstants()` L435 → `cuMenu()`, `cuPut()`
- `cuConversions()` L436 → `cuMenu()`, `cuPut()`
- `cuOptions()` L440 → `cuPut()`, `cuDraw()`, `cuMenu()`
- `cuLetters()` L458
- `cuAsk()` L459 → `cuField()`, `cuNumber()`, `cuSaid()`, `cuSave()`, `cuDraw()`, `cuFocus()`, `cuResult()`, `cuMath()`
- `cuReadEntry()` L471 → `cuResult()`, `cuSaid()`
- `cuCalcAsk()` L477 → `cuReadEntry()`, `cuLetters()`, `cuEquals()`, `cuSolveAsk()`, `cuAsk()`, `cuFull()`, `cuEnv()`, `cuShow()`
- `cuSolveAsk()` L491 → `cuReadEntry()`, `cuLetters()`, `cuAsk()`, `cuFull()`, `cuEnv()`, `cuMath()`
- `cuNumber()` L516 → `cuEnv()`
- … and 7 less-connected functions

### `app/static/calendar.js`

- `calYmd()` L44
- `calFromYmd()` L45
- `calAdd()` L46
- `calMidnight()` L47
- `calSameDay()` L48
- `calDays()` L49 → `calMidnight()`
- `calZone()` L50
- `calWeekStart()` L62 → `calAdd()`, `calMidnight()`
- `calTime()` L64
- `calLong()` L65
- `calRange()` L68 → `calAdd()`, `calWeekStart()`
- `calView()` L75
- `openCalendar()` L79 → `calBuild()`, `calCheck()`, `calRender()`, `calTick()`
- `calKeepFocus()` L91
- `calGoTo()` L100 → `openCalendar()`, `calFromYmd()`, `calGo()`, `calLoad()`, `calShowEvent()`
- `calBuild()` L114 → `calMidnight()`, `calGo()`, `calSetView()`, `calListsPop()`, `calNew()`, `calStep()`, `calPopClose()`, `calEdit()`, `calDelete()`, `calTick()`, +1
- `calTick()` L192 → `calNowLine()`, `calLoad()`, `calDraw()`, `calSameDay()`
- `calSave()` L213
- `calSetView()` L215 → `calSave()`, `calRender()`
- `calGo()` L222 → `calMidnight()`, `calRender()`
- `calStep()` L228 → `calView()`, `calAdd()`, `calSameDay()`, `calMidnight()`, `calRender()`
- `calLoad()` L240 → `calRange()`, `calYmd()`, `calZone()`, `calRender()`, `calNoteError()`, `calDraw()`, `calRenderSide()`
- `calColor()` L274
- `calCalendar()` L276
- `calEventColor()` L278 → `calCalendar()`, `calColor()`
- `calLong24()` L286
- `calLastDay()` L289 → `calMidnight()`
- `calRender()` L293 → `calView()`, `calRenderNote()`, `calRenderSide()`, `calRange()`, `calYmd()`, `calDraw()`
- `calDraw()` L310 → `calKeepFocus()`
- `calDrawNow()` L312 → `calView()`, `calTitle()`, `calPopClose()`, `calVisible()`, `calMonth()`, `calTimeGrid()`
- `calTitle()` L326 → `calLong()`, `calRange()`
- `calRenderSide()` L369 → `calKeepFocus()`
- `calRenderSideNow()` L371 → `calRenderSide()`, `calWeekStart()`, `calAdd()`, `calRange()`, `calLong()`, `calSameDay()`, `calView()`, `calGo()`, `calListsBox()`
- `calListsBox()` L401 → `calColor()`, `calSave()`, `calRenderSide()`, `calDraw()`
- `calListsPop()` L435 → `calPopClose()`, `calListsBox()`, `calPopOpen()`
- `calMonth()` L442 → `calRange()`, `calAdd()`, `calLong()`, `calYmd()`, `calSameDay()`, `calNew()`, `calCanEdit()`, `calDraw()`, `calRenderSide()`, `calGo()`, +7
- `calChip()` L545 → `calEventColor()`, `calTime()`, `calShowEvent()`, `calEventHooks()`, `calDayDrag()`
- `calAgenda()` L561 → `calAdd()`, `calLong()`, `calLong24()`, `calTime()`, `calEventColor()`, `calShowEvent()`
- `calTimeGrid()` L581 → `calRange()`, `CAL_HOUR()`, `calAdd()`, `calLong()`, `calSameDay()`, `calGo()`, `calSave()`, `calLong24()`, `calDays()`, `calLastDay()`, +10
- `calNowLine()` L705 → `calYmd()`, `CAL_HOUR()`, `calMidnight()`
- `calShowEvent()` L717 → `calEventColor()`, `calCalendar()`, `calLastDay()`, `calLong()`, `calSameDay()`, `calAdd()`, `calMidnight()`, `calTime()`, `calZone()`, `calRuleParse()`, +7
- `calPopOpen()` L785 → `calPopClose()`
- `calPopClose()` L807 → `calKeepFocus()`
- `calCanEdit()` L811
- `calMinutes()` L812
- `calWhen()` L818 → `calYmd()`
- `calFocus()` L823
- `calSend()` L825 → `calZone()`, `calLoad()`
- `calScope()` L837 → `calFocus()`
- `calEventHooks()` L855 → `calCanEdit()`, `calShowEvent()`, `calEdit()`, `calDelete()`
- `calColumnHooks()` L871 → `calCanEdit()`, `calNew()`, `calTime()`
- `calTimeDrag()` L919 → `calCanEdit()`, `calTime()`, `calShifted()`, `calDraw()`, `calCommit()`
- `calDayDrag()` L982 → `calEventColor()`, `calYmd()`, `calDays()`, `calCommit()`, `calShifted()`, `calCanEdit()`, `calFromYmd()`, `calAdd()`, `calRange()`, `calView()`
- `calCommit()` L1037 → `calScope()`, `calDraw()`, `calWhen()`, `calSend()`
- `calDelete()` L1049 → `calPopClose()`, `calScope()`, `calFocus()`, `calDraw()`, `calSend()`
- `calNew()` L1069 → `calCanEdit()`, `calMidnight()`, `calAdd()`, `calEditor()`, `calSameDay()`
- `calEdit()` L1085 → `calPopClose()`, `calEditor()`
- `calRuleParse()` L1093 → `calYmd()`
- `calRuleSentence()` L1136 → `calWdName()`, `calList()`, `calMonthName()`, `calFromYmd()`
- `calEditor()` L1159 → `calAdd()`, `calYmd()`, `calMinutes()`, `calRuleParse()`, `calRulePreset()`, `calFromYmd()`, `calRuleSentence()`, `calWdName()`, `calMonthName()`, `calCalendar()`, +10
- … and 14 less-connected functions

### `app/static/car.js`

- `carOn()` L35
- `setCar()` L37 → `carOn()`, `carShow()`
- `carLeave()` L56 → `setCar()`
- `carBuild()` L67 → `carLeave()`, `carPaging()`, `carSeekBar()`, `carLyricsMode()`, `carFull()`, `carMusicReady()`, `carPods()`, `carNavigate()`
- `carPaging()` L120
- `carShow()` L174 → `carBuild()`, `carUpdate()`, `carPlacesLoad()`, `carNextEvent()`
- `carDuration()` L187 → `carPods()`, `carMusicReady()`
- `carClock()` L192
- `carShowAt()` L197 → `carDuration()`, `carClock()`
- `carSeekBar()` L206 → `carDuration()`, `carShowAt()`, `carPods()`, `carUpdate()`
- `carPods()` L234
- `carMusicReady()` L235
- `carToggle()` L237 → `carPods()`, `carMusicReady()`
- `carUpdate()` L248 → `carOn()`, `carNextEvent()`, `carEventShow()`, `carPods()`, `carMusicReady()`, `carLyricsLoad()`, `carShowAt()`
- `carLyricsWanted()` L298
- `carLyricsLoad()` L300 → `carLyricsWanted()`, `carMusicReady()`, `carPods()`, `carLyricsDraw()`
- `carLyricsDraw()` L319 → `carPods()`, `carLyricsFollow()`
- `carLyricsFollow()` L332 → `carLyricsWanted()`
- `carLyricsMode()` L353 → `carGlide()`, `carLyricsLoad()`
- `carGlide()` L361
- `carFull()` L376 → `carMorph()`, `carLyricsLoad()`
- `carMorph()` L395 → `carLyricsFollow()`
- `carNextEvent()` L409 → `carEventShow()`
- `carEventShow()` L416
- `carPlacesClean()` L431
- `carPlaces()` L435 → `carPlacesClean()`
- `carPlacesLoad()` L437 → `carPlaces()`, `carPlacesClean()`, `carPlacesSave()`
- `carPlacesSave()` L448 → `carPlacesClean()`
- `carGo()` L457 → `carPlaces()`, `carPlacesSave()`
- `carPlacesChange()` L469 → `carPlaces()`, `carPlacesSave()`
- `carNavigate()` L478 → `carGo()`, `carNavigateDraw()`, `carPlacesLoad()`
- `carCorner()` L494
- `carNavigateDraw()` L500 → `carPlaces()`, `carCorner()`, `carPlacesChange()`, `carGo()`
- `carNameIt()` L536 → `carPlaces()`, `carPlacesChange()`, `carNavigateDraw()`, `carCorner()`

### `app/static/clock.js`

- `clData()` L42
- `clSave()` L49 → `clSendSoon()`
- `clSendSoon()` L57
- `clSync()` L66 → `clSendSoon()`, `clRingEnd()`, `clRender()`
- `clockNextAlarm()` L81 → `clData()`, `clNextFire()`
- `clNextFire()` L92
- `openClock()` L105 → `clBuild()`, `clRender()`
- `toggleClock()` L111 → `openClock()`
- `closeClock()` L112
- `clBuild()` L117
- `clRender()` L132
- `clHead()` L148 → `clRender()`
- `clTz()` L165
- `clCity()` L166
- `clOffset()` L168
- `clParts()` L174
- `clAlarmTime()` L179 → `clParts()`
- `clDaysText()` L184
- `clDuration()` L192
- `clWorld()` L201 → `clRender()`, `clData()`, `clOffset()`, `clTz()`, `clParts()`, `clSave()`, `clCity()`, `clHead()`, `clMap()`
- `clMap()` L240 → `clTz()`, `clCity()`, `clParts()`
- `clAddCity()` L286 → `clTz()`, `clCity()`, `clData()`, `clSave()`, `clRender()`
- `clAlarms()` L316 → `clData()`, `clAlarmTime()`, `clSave()`, `clSaysWhen()`, `clDaysText()`, `clAlarmEditor()`, `clHead()`
- `clSaysWhen()` L347 → `clNextFire()`
- `clAlarmEditor()` L355 → `clSoundPicker()`, `clData()`, `clSave()`, `clSoundStop()`, `clRender()`, `clSaysWhen()`
- `clSoundPicker()` L402 → `clSoundPlay()`, `clSoundStop()`
- `clSwElapsed()` L410
- `clStopwatch()` L412 → `clRender()`, `clData()`, `clSave()`, `clSwElapsed()`, `clDial()`, `clDuration()`
- `clDial()` L465
- `clTimerLeft()` L490
- `clTimers()` L492 → `clRender()`, `clData()`, `clHead()`, `clDuration()`, `clSave()`, `clSoundPicker()`, `clSoundStop()`, `clStartTimer()`, `clTimerLeft()`
- `clStartTimer()` L555 → `clData()`, `clSave()`, `clRender()`
- `clCheck()` L567 → `clData()`, `clSave()`, `clRender()`, `clDuration()`, `clRing()`, `clDue()`, `clAlarmTime()`
- `clDue()` L593
- `clRing()` L598 → `clData()`, `clRingEnd()`, `clSave()`, `clStartTimer()`, `clSoundPlay()`
- `clRingEnd()` L637 → `clData()`, `clSave()`, `clSoundStop()`
- `clNotes()` L655
- `clWav()` L664 → `clNotes()`
- `clPlayer()` L687
- `clUnlock()` L696 → `clPlayer()`, `clWav()`
- `clSoundPlay()` L705 → `clSoundStop()`, `clPlayer()`, `clWav()`
- `clSoundStop()` L714

### `app/static/contacts.js`

- `ctDav()` L31
- `ctOnline()` L32 → `ctDav()`
- `ctGet()` L36
- `ctPost()` L43
- `openContacts()` L52 → `ctBuild()`, `ctLoad()`
- `toggleContacts()` L57 → `openContacts()`
- `closeContacts()` L58
- `ctGoTo()` L60 → `openContacts()`, `ctOnline()`, `ctShow()`
- `ctBuild()` L65 → `ctLoadList()`, `ctShow()`
- `ctLoad()` L91 → `ctGet()`, `ctSource()`, `ctList()`, `ctOnline()`, `ctShow()`, `ctLoadList()`, `ctRender()`
- `ctLoadList()` L99 → `ctDav()`, `ctGet()`, `ctList()`, `ctOnline()`
- `ctAvatar()` L125
- `ctList()` L133 → `ctRows()`
- `ctRows()` L139 → `ctOnline()`, `ctAvatar()`, `ctShow()`
- `ctSource()` L161 → `ctDav()`, `ctShow()`
- `ctShow()` L168 → `ctList()`
- `ctRender()` L176 → `ctShow()`, `ctConnectPage()`, `ctOnline()`, `ctCardPage()`, `ctDav()`, `ctPersonPage()`, `ctCardEdit()`, `ctEditPage()`, `ctLoadList()`, `ctRows()`
- `ctPersonPage()` L207 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`, `ctAvatar()`, `ctTogether()`
- `ctTogether()` L303
- `ctEditPage()` L342 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`
- `ctConnectPage()` L373 → `ctDav()`, `ctOnline()`, `ctPost()`, `ctLoad()`, `ctShow()`
- `ctTypeName()` L423
- `ctCardPage()` L425 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`, `ctTypeName()`, `ctAvatar()`, `ctTogether()`
- `ctCardEdit()` L502 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`

### `app/static/desk.js`

- `widgetSize()` L27
- `deskApps()` L48
- `onDesk()` L56 → `deskApps()`
- `setOnDesk()` L57 → `deskApps()`, `deskPlaces()`, `saveDeskPlaces()`, `pinName()`, `renderDesk()`
- `pinName()` L68
- `deskHomeNode()` L73 → `deskRows()`, `placeIcon()`
- `deskAppNodes()` L85 → `deskPlaces()`, `deskApps()`, `deskHomeNode()`, `deskRows()`, `placeIcon()`
- `deskWidgetList()` L103
- `saveDeskWidgets()` L111
- `deskCols()` L114
- `underWidget()` L118 → `deskWidgetList()`, `widgetSize()`
- `fitsWidget()` L124 → `deskRows()`, `underWidget()`
- `widgetSpot()` L133 → `deskRows()`, `deskCols()`, `fitsWidget()`
- `iconUnderWidget()` L146 → `underWidget()`
- `separateWidgets()` L152 → `deskWidgetList()`, `widgetSize()`, `widgetSpot()`, `saveDeskWidgets()`
- `clearUnderWidgets()` L167 → `separateWidgets()`
- `addDeskWidget()` L171 → `deskWidgetList()`, `widgetSize()`, `deskCols()`, `widgetSpot()`, `saveDeskWidgets()`, `clearUnderWidgets()`, `renderDesk()`
- `removeDeskWidget()` L181 → `deskWidgetList()`, `saveDeskWidgets()`, `renderDesk()`
- `deskWidgetNodes()` L187 → `deskWidgetList()`, `widgetSize()`, `deskRows()`
- `updateDeskWidgets()` L209
- `deskWidgetPicker()` L215 → `addDeskWidget()`
- `deskPlaces()` L237
- `saveDeskPlaces()` L240
- `deskRows()` L243
- `placeIcon()` L246
- `deskNode()` L251
- `iconsOverlap()` L255
- `placeKey()` L263
- `slotRow()` L264
- `deskOrder()` L265 → `deskIcons()`
- `deskTaken()` L272 → `deskWidgetList()`, `widgetSize()`, `deskIcons()`, `placeKey()`
- `cellFree()` L285 → `deskRows()`
- `nearestFree()` L291 → `deskRows()`, `deskCols()`, `cellFree()`
- `firstFree()` L304 → `deskCols()`, `cellFree()`, `deskRows()`
- `deskLayout()` L314 → `deskPlaces()`, `deskTaken()`, `deskOrder()`, `placeKey()`, `slotRow()`, `deskRows()`, `cellFree()`, `placeIcon()`, `nearestFree()`, `firstFree()`, +2
- `deskPut()` L353 → `slotRow()`, `deskTaken()`, `cellFree()`, `nearestFree()`
- `refreshDesk()` L360 → `renderDesk()`
- `renderDesk()` L372 → `deskAppNodes()`, `deskWidgetNodes()`, `deskLayout()`, `deskPlaces()`, `deskRows()`, `placeIcon()`, `deskPickedFiles()`, `deskIcons()`, `deskPick()`, `deskKey()`
- `deskIcons()` L413
- `deskKey()` L414
- `deskPickedFiles()` L415 → `deskIcons()`
- `deskSetPicked()` L417 → `deskIcons()`, `deskKey()`
- `deskPick()` L422 → `deskKey()`, `deskIcons()`, `deskSetPicked()`
- `deskDown()` L443 → `deskSetPicked()`
- `deskTarget()` L457
- `deskMove()` L472 → `deskIcons()`, `deskTarget()`
- `deskUp()` L502 → `moveDeskWidget()`, `deskGroupUp()`, `deskPlace()`, `deskTarget()`, `deskMoveTo()`
- `deskGroupUp()` L528 → `deskTarget()`, `deskPlaces()`, `saveDeskPlaces()`, `deskCellAt()`, `iconCell()`, `deskPut()`, `deskLayout()`
- `moveDeskWidget()` L566 → `deskCellAt()`, `deskWidgetList()`, `widgetSize()`, `widgetSpot()`, `saveDeskWidgets()`, `clearUnderWidgets()`, `renderDesk()`
- `deskMoveTo()` L581 → `deskPlaces()`, `saveDeskPlaces()`
- `deskCellAt()` L593 → `deskRows()`
- `iconCell()` L599 → `deskRows()`
- `rememberDeskPlace()` L603 → `deskPut()`, `iconCell()`, `saveDeskPlaces()`
- `deskPlace()` L609 → `deskCellAt()`, `iconCell()`, `deskPut()`, `saveDeskPlaces()`, `deskLayout()`
- `deskMenu()` L616 → `setOnDesk()`, `deskWidgetList()`, `removeDeskWidget()`, `deskKey()`, `deskSetPicked()`, `deskPickedFiles()`, `deskCellAt()`, `deskWidgetPicker()`

### `app/static/dialer.js`

- `phData()` L36
- `phSave()` L40
- `phSync()` L48 → `phData()`, `phSave()`, `phRender()`
- `phDial()` L59
- `phTail()` L61 → `phDial()`
- `phCall()` L65 → `phDial()`, `phWho()`, `phData()`, `phSave()`, `phRender()`
- `phWho()` L82 → `phTail()`
- `phPeople()` L89
- `openPhone()` L99 → `phBuild()`, `phRender()`, `phPeople()`
- `togglePhone()` L106 → `openPhone()`
- `closePhone()` L107
- `phBuild()` L109 → `phType()`, `phKeypadShow()`, `phCall()`, `phDial()`
- `phRender()` L136 → `phWho()`
- `phAvatar()` L158
- `phCallButton()` L162 → `phCall()`
- `phWhen()` L169
- `phHistory()` L177 → `phData()`, `phWhen()`
- `phRow()` L189
- `phFavorites()` L197 → `phData()`, `phSave()`, `phCall()`, `phRow()`
- `phRecents()` L212 → `phData()`, `phWho()`, `phCallButton()`, `phWhen()`, `phRow()`, `phSave()`
- `phContacts()` L231 → `phTail()`, `phAvatar()`
- `phPerson()` L256 → `phRender()`, `phData()`, `phTail()`, `phSave()`, `phCall()`, `phCallButton()`, `phRow()`, `phAvatar()`, `phHistory()`
- `phNumber()` L282 → `phRender()`, `phData()`, `phTail()`, `phSave()`, `phAvatar()`, `phCall()`, `phCallButton()`, `phHistory()`, `phRow()`
- `phKeypad()` L303 → `phType()`, `phCall()`, `phData()`, `phKeypadShow()`
- `phType()` L333 → `phKeypadShow()`
- `phKeypadShow()` L338 → `phWho()`

### `app/static/documents-change.js`

- `docDo()` L13
- `docMenu()` L22 → `docAppMenu()`, `docOpenMenu()`, `docDocMenu()`, `docTrashMenu()`, `docFileMenu()`, `docThingMenu()`
- `docOpenMenu()` L34 → `docDocMenu()`, `docFileMenu()`
- `docDocMenu()` L36 → `docEdit()`, `docRename()`, `docRedate()`, `docDelete()`
- `docTrashMenu()` L57 → `docForget()`, `docPutBack()`
- `docThingMenu()` L62 → `docDo()`, `docsAgain()`
- `docAppMenu()` L77 → `docsAgain()`
- `docEdit()` L93 → `docDo()`, `docsAgain()`, `docPlace()`, `docsCounts()`
- `docPlace()` L101 → `docTakeOut()`
- `docTakeOut()` L111
- `docRename()` L122 → `docEdit()`
- `docRedate()` L127 → `docEdit()`
- `docCalled()` L137
- `docDelete()` L139 → `docCalled()`, `docDo()`, `docLeave()`, `docTakeOut()`, `docsCounts()`
- `docLeave()` L148
- `docPutBack()` L155 → `docDo()`, `docCalled()`, `docTakeOut()`, `docsCounts()`
- `docForget()` L161 → `docCalled()`, `docDo()`, `docTakeOut()`
- `docDeleteKey()` L166 → `docDeleteFile()`, `docDelete()`, `docForget()`
- `docsCounts()` L176
- `docsAgain()` L182 → `docsCounts()`
- `docPaperlessOwn()` L191
- `docFileMenu()` L193 → `docPaperlessOwn()`, `docLeave()`, `docLocalAgain()`, `docDeleteFile()`
- `docDeleteFile()` L209 → `docPaperlessOwn()`, `docLeave()`, `docLocalAgain()`
- `docLocalAgain()` L218

### `app/static/documents.js`

- `docGet()` L35
- `docDate()` L42
- `docColor()` L43
- `openDocuments()` L47 → `docsBuild()`, `docsCheck()`
- `toggleDocuments()` L53 → `openDocuments()`
- `closeDocuments()` L55
- `docsBuild()` L57 → `docNav()`, `docRenderSide()`, `docShow()`, `docUpload()`, `docSendable()`, `docCopyLocal()`, `docUploadPaths()`
- `docsCheck()` L114 → `docGet()`, `docIndexMeta()`, `docRenderSide()`, `docRender()`
- `docIndexMeta()` L123
- `docSavePrefs()` L128
- `docRenderSide()` L132 → `docColor()`, `docShow()`, `docSavePrefs()`
- `docAdd()` L178 → `docCopyLocal()`, `docUploadPaths()`
- `docShow()` L184 → `docRender()`
- `docNav()` L196 → `docRender()`, `docRenderSide()`
- `docRender()` L208 → `docSetupPage()`, `docLocalDoc()`, `docDocView()`
- `docSetupPage()` L223 → `docShow()`
- `docTitleFor()` L245
- `docParams()` L256
- `docListView()` L267 → `docTitleFor()`, `docRender()`, `docSavePrefs()`, `docFilterChips()`, `docMore()`
- `docSwitchMode()` L290 → `docSavePrefs()`, `docRender()`
- `docMore()` L296 → `docGet()`, `docParams()`, `docCount()`
- `docNode()` L313 → `docCard()`, `docRow()`, `docShow()`
- `docCount()` L325
- `docFilterChips()` L330 → `docShow()`
- `docTagChips()` L347 → `docColor()`
- `docHighlights()` L359
- `docCard()` L375 → `docDate()`, `docTagChips()`, `docHighlights()`
- `docRow()` L388 → `docHighlights()`, `docTagChips()`, `docDate()`
- `docSendable()` L407
- `docUploadPaths()` L408 → `docsRefreshSoon()`
- `docCopyLocal()` L424
- `docReloadLocal()` L431 → `docGet()`, `docRenderSide()`, `docRender()`
- `docDownloadTo()` L439
- `docInfoToggle()` L453
- `docDownload()` L459 → `docDownloadTo()`
- `docMoreButton()` L471
- `docDocView()` L477 → `docGet()`, `docNav()`, `docShow()`, `docDownload()`, `docColor()`, `docDate()`, `docMoreButton()`, `docInfoToggle()`, `docDeadlines()`
- `docDeadlines()` L533
- `docUpload()` L549 → `docsRefreshSoon()`
- `docsRefreshSoon()` L573 → `docGet()`, `docIndexMeta()`, `docRenderSide()`, `docRender()`
- `docLocalNote()` L588 → `docShow()`
- `docLocalName()` L603
- `docLocalList()` L605 → `docLocalName()`, `docRender()`, `docSavePrefs()`, `docLocalNote()`, `docShow()`
- `docDownloadFile()` L635 → `docDownloadTo()`
- `docLocalDoc()` L642 → `docNav()`, `docShow()`, `docDownloadFile()`, `docLocalName()`, `docLocalNote()`, `docMoreButton()`, `docInfoToggle()`

### `app/static/drawer.js`

- `drawerOpen()` L9
- `toggleDrawer()` L11 → `closeDrawer()`, `drawerOpen()`, `openDrawer()`
- `openDrawer()` L16 → `renderDrawer()`
- `closeDrawer()` L30 → `drawerOpen()`
- `drawerMatches()` L38
- `builtIns()` L80
- `builtInTile()` L82 → `closeDrawer()`
- `renderLibrary()` L101 → `closeDrawer()`, `builtIns()`
- `renderDrawer()` L133 → `renderLibrary()`, `drawerMatches()`, `builtIns()`

### `app/static/files.js`

- `hostPath()` L26
- `copyLocationItem()` L31 → `hostPath()`
- `makeFileWin()` L43 → `wireFiles()`, `filesNav()`
- `filesHere()` L54
- `filesWent()` L55
- `filesNav()` L60 → `filesHere()`, `showTrash()`, `showFolder()`
- `mainFiles()` L67
- `frontFiles()` L68 → `mainFiles()`
- `fileWinOf()` L69
- `join()` L90
- `parentOf()` L91
- `placeOf()` L92
- `fileUrl()` L93
- `when()` L95
- `openFiles()` L111 → `showFolder()`
- `newFilesWindow()` L119 → `filesHome()`, `openFiles()`, `makeFileWin()`, `closeFiles()`
- `showFolder()` L147 → `filesHere()`, `filesHosts()`, `filesWent()`, `renderFiles()`
- `crumbs()` L175 → `showFolder()`
- `crumbsEdit()` L190 → `hostPath()`, `crumbs()`, `renderTrash()`, `filesTyped()`, `showFolder()`
- `renderPlaces()` L230 → `tsOpen()`, `tsStale()`, `tsStatus()`, `showFolder()`, `showTrash()`
- `tsStatus()` L268 → `tsStale()`
- `tsReceive()` L302 → `tsStatus()`, `tsExplain()`, `refreshFiles()`
- `tsOpen()` L320 → `tsReceive()`, `showFolder()`
- `tsSendItem()` L329 → `tsSend()`
- `tsSend()` L330 → `tsStatus()`, `tsExplain()`
- `renderFiles()` L363 → `renderPlaces()`, `renderNote()`, `renderTools()`, `renderTrash()`, `crumbs()`, `hiddenShown()`, `sortEntries()`, `join()`, `when()`, `openEntry()`, +6
- `filesSort()` L411
- `sortEntries()` L415 → `filesSort()`, `byName()`, `extOf()`
- `setFilesSort()` L423 → `filesSort()`, `renderFiles()`
- `renderTools()` L428 → `filesSort()`
- `entryKeys()` L449 → `pickedPaths()`, `deletePaths()`, `renamePath()`, `clip()`, `clipPaths()`, `pickable()`, `setPicked()`, `entryMenu()`
- `pickable()` L481
- `pickedPaths()` L482
- `setPicked()` L484
- `pickRow()` L489 → `setPicked()`, `pickable()`
- `manyMenu()` L509 → `downloadManyItem()`, `tsSendable()`, `tsSendItem()`, `clipPaths()`, `deletePaths()`
- `entryMenu()` L582 → `openEntry()`, `newFilesWindow()`, `editFile()`, `downloadFile()`, `downloadFolder()`, `shareFile()`, `unshareFile()`, `tsSendable()`, `tsSendItem()`, `clip()`, +4
- `openEntry()` L609 → `filesOpen()`, `frontFiles()`, `openFiles()`, `showFolder()`, `viewFile()`, `downloadFile()`
- `downloadFile()` L623 → `fileUrl()`
- `unshareFile()` L662 → `filesPost()`, `refreshFiles()`
- `nameDialog()` L704
- `rootOk()` L725 → `placeOf()`
- `filesPost()` L737
- `newFolder()` L763 → `rootOk()`, `nameDialog()`, `filesPost()`, `refreshFiles()`
- `newTextFile()` L769 → `rootOk()`, `nameDialog()`, `filesPost()`, `join()`, `refreshFiles()`
- `renamePath()` L779 → `rootOk()`, `nameDialog()`, `filesPost()`, `refreshFiles()`
- `deletePaths()` L785 → `rootOk()`, `filesPost()`, `refreshFiles()`
- `refreshFiles()` L796 → `showFolder()`
- `clip()` L803 → `renderTools()`
- `clipPaths()` L809 → `clip()`, `renderTools()`
- `paste()` L816 → `rootOk()`, `filesPost()`, `watchTask()`, `refreshFiles()`
- `watchTask()` L829 → `pollTasks()`
- `copyInto()` L874 → `filesPost()`, `watchTask()`, `refreshFiles()`
- `uploadFiles()` L882 → `placeOf()`, `showFolder()`
- `showTrash()` L911 → `filesHere()`, `filesWent()`, `renderFiles()`
- `renderTrash()` L925 → `rootOk()`, `filesPost()`, `fromLabel()`, `showTrash()`, `when()`
- `fileDropTarget()` L985 → `appDropTarget()`, `fileWinOf()`
- `fileUp()` L1026 → `fileDropTarget()`, `deletePaths()`, `parentOf()`, `rootOk()`, `filesPost()`, `watchTask()`, `fromLabel()`, `refreshFiles()`
- `folderMenu()` L1057 → `newFolder()`, `newTextFile()`, `paste()`, `copyInto()`, `mainFiles()`, `uploadFrom()`, `tsItem()`
- `wireFiles()` L1068 → `closeFiles()`, `setFilesSort()`, `filesSort()`, `folderMenu()`, `dragBox()`, `pickable()`, `setPicked()`, `showFolder()`, `parentOf()`, `crumbsEdit()`, +10
- … and 32 less-connected functions

### `app/static/folders.js`

- `folderTile()` L13 → `openFolder()`
- `saveFolders()` L29 → `renderFolder()`
- `orderOf()` L49
- `copyFolders()` L54
- `newFolderId()` L56
- `mergeOnto()` L63 → `copyFolders()`, `orderOf()`, `saveFolders()`, `newFolderId()`
- `addToFolder()` L81 → `copyFolders()`, `orderOf()`, `saveFolders()`
- `removeFromFolder()` L90 → `closeFolder()`, `saveFolders()`, `copyFolders()`, `orderOf()`
- `dissolveFolder()` L108 → `copyFolders()`, `orderOf()`, `closeFolder()`, `saveFolders()`
- `renameFolder()` L120 → `copyFolders()`, `saveFolders()`
- `folderDialog()` L129 → `addToFolder()`, `copyFolders()`, `newFolderId()`, `orderOf()`, `saveFolders()`
- `openFolder()` L160 → `renderFolder()`
- `closeFolder()` L168
- `renderFolder()` L179 → `closeFolder()`
- `folderDragEnd()` L200 → `removeFromFolder()`, `copyFolders()`, `saveFolders()`

### `app/static/gallery.js`

- `gaThumb()` L38
- `gaQuery()` L39
- `gaRowHeight()` L40
- `gaLocal()` L44
- `gaDay()` L47
- `gaDayLabel()` L48 → `gaDay()`
- `gaMonthLabel()` L55
- `gaGet()` L61
- `openGallery()` L70 → `galleryBuild()`, `galleryCheck()`
- `galleryBuild()` L83 → `gaRenderSide()`, `gaShow()`
- `galleryCheck()` L109 → `gaGet()`, `gaRenderSide()`, `gaRender()`
- `gaRenderSide()` L124 → `gaShow()`, `gaImmichApp()`
- `gaShow()` L153 → `gaRender()`
- `gaNav()` L164 → `gaStep()`, `gaRender()`, `gaRenderSide()`
- `gaRender()` L177 → `gaStopTimeline()`, `gaSetupPage()`, `gaLocalPhotos()`, `gaPhotosView()`, `gaTimelineInto()`, `gaAlbumsView()`, `gaAlbumView()`, `gaPersonView()`, `gaSearchView()`, `gaPlacesView()`, +1
- `gaSetupPage()` L218 → `gaShow()`
- `gaTimelineInto()` L245 → `gaGet()`, `gaQuery()`, `gaEstimate()`, `gaMonthLabel()`, `gaHideBucket()`, `gaShowBucket()`
- `gaEstimate()` L276 → `gaRowHeight()`
- `gaLoadBucket()` L282 → `gaGet()`, `gaQuery()`
- `gaShowBucket()` L292 → `gaLoadBucket()`, `gaDrawBucket()`
- `gaDrawBucket()` L300 → `gaLayout()`, `gaTile()`
- `gaHideBucket()` L310
- `gaRelayout()` L319 → `gaDrawFaces()`, `gaDrawBucket()`, `gaEstimate()`
- `gaLayout()` L333 → `gaRowHeight()`, `gaLocal()`, `gaDay()`, `gaDayLabel()`
- `gaTile()` L363 → `gaThumb()`, `gaDuration()`, `gaOpen()`, `gaMenuItems()`
- `gaPhotosView()` L382 → `gaGet()`, `gaThumb()`, `gaMemorySource()`, `gaOpen()`, `gaTimelineInto()`
- `gaAlbumsView()` L405 → `gaGet()`, `gaThumb()`, `gaShow()`
- `gaAlbumView()` L425 → `gaGet()`, `gaDownloadAlbum()`, `gaTimelineInto()`
- `gaDownloadAlbum()` L437 → `gaGet()`
- `gaPlacesView()` L454 → `gaGet()`, `gaThumb()`, `gaShow()`
- `gaPeopleView()` L467 → `gaGet()`, `gaShow()`, `gaRender()`
- `gaPersonView()` L485 → `gaGet()`, `gaTimelineInto()`
- `gaSearchView()` L496 → `gaLayout()`, `gaTile()`
- `gaOpen()` L530 → `gaBuildViewer()`, `gaShowAsset()`
- `gaPhotoWindow()` L540 → `gaViewerKeys()`
- `gaBuildViewer()` L553 → `gaPlayLive()`, `gaReveal()`, `gaRenderInfo()`, `gaDownload()`, `gaStep()`, `gaFind()`, `gaMenuItems()`, `gaCloseViewer()`, `gaPhotoWindow()`
- `gaCloseViewer()` L596
- `gaNeighbor()` L607 → `gaLoadBucket()`
- `gaFind()` L631
- `gaStep()` L638 → `gaNeighbor()`, `gaShowAsset()`
- `gaShowAsset()` L645 → `gaFind()`, `gaSegments()`, `gaShowFile()`, `gaThumb()`, `gaDayLabel()`, `gaLocal()`, `gaNeighbor()`, `gaGet()`, `gaWhen()`, `gaDrawFaces()`, +1
- `gaDrawFaces()` L699
- `gaWhen()` L721
- `gaRenderInfo()` L726 → `gaCloseViewer()`, `gaShow()`, `gaWhen()`, `gaGet()`
- `gaPlayLive()` L769 → `gaFind()`
- `gaDownload()` L779 → `gaDownloadId()`
- `gaViewerKeys()` L790 → `gaCloseViewer()`, `gaStep()`, `gaRenderInfo()`
- `gaReveal()` L829 → `gaFind()`, `gaCloseViewer()`, `gaShow()`, `gaShowBucket()`
- `gaMenuItems()` L863 → `gaDownloadId()`, `gaFavorite()`, `gaArchive()`, `gaAddToAlbum()`, `gaTrash()`
- `gaChange()` L876
- `gaFavorite()` L887 → `gaChange()`, `gaGone()`
- `gaArchive()` L900 → `gaChange()`, `gaGone()`
- `gaTrash()` L906 → `gaChange()`, `gaGone()`
- `gaGone()` L914 → `gaNeighbor()`, `gaShowAsset()`, `gaCloseViewer()`, `gaDrawBucket()`
- `gaAddToAlbum()` L932 → `gaGet()`, `gaThumb()`, `gaChange()`
- `gaMapView()` L974 → `gaGet()`, `gaMercator()`
- `draw()` L1009 → `gaTileUrl()`, `gaThumb()`, `openCluster()`, `fit()`
- `openCluster()` L1092 → `fit()`, `gaThumb()`, `gaOpen()`
- `gaLocalPhotos()` L1204 → `gaLocalNote()`, `gaEstimate()`, `gaMonthLabel()`, `gaHideBucket()`, `gaShowBucket()`
- `gaShowFile()` L1238 → `gaDayLabel()`, `gaLocal()`, `gaNeighbor()`
- … and 14 less-connected functions

### `app/static/hass-calendar.js`

- `hcSays()` L11
- `hcPage()` L18 → `hcDraw()`
- `hcDraw()` L25 → `hcSays()`

### `app/static/hass-setup.js`

- `haButton()` L16
- `haInput()` L17
- `haLabel()` L18
- `haPick()` L19
- `haPage()` L22 → `haLeave()`
- `haLeave()` L32
- `haTry()` L37
- `haChange()` L43 → `haTry()`
- `haOwnPage()` L44
- `haAddPage()` L48 → `haPage()`, `haInput()`, `haStart()`, `haButton()`, `haChange()`, `haTry()`
- `haStart()` L73 → `haStep()`
- `haStep()` L77 → `haPage()`, `haTry()`, `haButton()`, `haDrawStep()`
- `haDrawStep()` L87 → `haPage()`, `haButton()`, `haOwnPage()`, `haAdded()`
- `haAnswer()` L139 → `haDrawStep()`
- `haField()` L154 → `haInput()`, `haLabel()`, `haPick()`
- `haAdded()` L198 → `haButton()`, `haDeviceRow()`
- `haDeviceRow()` L212 → `haChange()`, `haPick()`
- `haSetupPage()` L232 → `haPage()`, `haTry()`, `haButton()`, `haChange()`, `haDeviceRow()`, `haPlaceForm()`, `haOwnPage()`
- `haPlaceForm()` L259 → `haInput()`, `haPick()`, `haButton()`, `haLabel()`
- `haTurns()` L295
- `haWhere()` L296
- `haAutomationPage()` L298 → `haTry()`, `haPage()`, `haInput()`, `haPick()`, `haWhere()`, `haTurns()`, `haLabel()`, `haButton()`
- `haCardMenu()` L375 → `haChange()`, `haHistory()`, `haAutomationPage()`
- `haHistory()` L386 → `haTry()`
- `haSaveScene()` L409 → `haChange()`
- `haCode()` L415 → `haInput()`

### `app/static/hass.js`

- `haApi()` L35
- `openHass()` L44 → `haBuild()`, `haRefresh()`, `haLoad()`
- `toggleHass()` L50 → `openHass()`
- `closeHass()` L51
- `haBuild()` L53 → `haDraw()`, `haRefresh()`
- `haSay()` L73
- `haLoad()` L79 → `haSay()`, `haApi()`, `haDraw()`
- `haRefresh()` L92 → `haConnectPage()`, `haDraw()`, `haApi()`
- `haDead()` L108
- `haIsOn()` L109
- `haIn()` L119
- `haCap()` L128
- `haRound()` L129
- `haSaid()` L130 → `haDead()`, `haCap()`, `haRound()`
- `haSide()` L153 → `haGo()`, `haIsOn()`
- `haGo()` L167 → `haDraw()`
- `haDraw()` L177 → `haSide()`, `haIn()`, `haLightsOff()`
- `haCard()` L200 → `haDrawCard()`
- `haDrawCard()` L209 → `haDead()`, `haIsOn()`, `haSaid()`, `haDo()`, `haRound()`, `haCap()`, `haCamera()`
- `haCamera()` L280
- `haDo()` L292 → `haDraw()`, `haApi()`, `haConnectPage()`, `haRefresh()`
- `haLightsOff()` L310 → `haApi()`, `haRefresh()`
- `haConnectPage()` L318 → `haSide()`, `haApi()`, `haLoad()`

### `app/static/home/base.js`

- `el()` L58
- `svg()` L71
- `settingsFile()` L87
- `settingsThen()` L88
- `api()` L90
- `motionOK()` L101
- `fadeBackground()` L106 → `motionOK()`

### `app/static/home/collections.js`

- `isOwnPage()` L21
- `ownApps()` L25
- `homeGroups()` L43 → `ownApps()`, `groupApps()`
- `groupApps()` L51
- `draw()` L79 → `goToPage()`, `setPageCount()`
- `setPageCount()` L108 → `goToPage()`, `updatePager()`
- `goToPage()` L125 → `pageGlideStop()`, `updatePager()`
- `updatePager()` L133
- `onPagesScroll()` L140 → `updatePager()`
- `pageRubber()` L172
- `pageUnrubber()` L173
- `pageShow()` L176
- `pageGlideStop()` L184
- `pageGlide()` L191 → `pageGlideStop()`, `pageShow()`, `goToPage()`
- `onPagesWheel()` L221 → `goToPage()`
- `onPagesDown()` L239 → `pageGlideStop()`, `pageUnrubber()`, `pageShow()`
- `onPagesMove()` L255 → `pageRubber()`, `pageShow()`
- `onPagesUp()` L284 → `pageGlide()`

### `app/static/home/dock.js`

- `helperUnit()` L8
- `appById()` L10
- `computerName()` L25
- `nameChanged()` L30 → `buildDock()`
- `pinFor()` L67 → `appById()`
- `phoneLayout()` L71
- `bounce()` L73
- `fixedDockItem()` L83 → `bounce()`
- `builtinDockItem()` L98 → `bounce()`
- `pinnedDockItem()` L114 → `builtinDockItem()`, `bounce()`
- `dockKeyFor()` L132
- `buildDock()` L133 → `phoneLayout()`, `dockKeyFor()`
- `isPinned()` L181
- `setPinned()` L184 → `buildDock()`
- `dockDims()` L206 → `phoneLayout()`
- `sizeDock()` L221 → `dockDims()`
- `magnify()` L232 → `phoneLayout()`, `dockDims()`

### `app/static/home/grid.js`

- `loadWallpaper()` L7
- `hue()` L24
- `initials()` L30
- `monogram()` L36 → `hue()`, `initials()`
- `plateFor()` L43 → `monogram()`
- `tile()` L57 → `ownTile()`, `plateFor()`, `setStatus()`
- `ownTile()` L88
- `setStatus()` L104
- `geometry()` L117
- `layout()` L126 → `geometry()`, `gridKey()`
- `gridKey()` L181

### `app/static/home/lava.js`

- `coverPalette()` L20
- `lavaTone()` L45
- `coverLava()` L61 → `coverPalette()`
- `lavaTick()` L80 → `lavaDraw()`
- `lavaDraw()` L93
- `viewIn()` L132
- `ghostOut()` L142
- `favBusy()` L158
- `favPress()` L159 → `favBusy()`, `favPop()`
- `favPop()` L172
- `viewBack()` L209 → `viewIn()`
- `viewFwd()` L210 → `viewIn()`
- `flip()` L215

### `app/static/home/lock.js`

- `tabIsIn()` L12
- `markTab()` L15
- `startKeepAlive()` L26 → `stopKeepAlive()`, `showLock()`
- `stopKeepAlive()` L32
- `showLock()` L37 → `markTab()`, `stopKeepAlive()`
- `unlock()` L66 → `markTab()`, `showDesktop()`
- `logout()` L103 → `showLock()`
- `showDesktop()` L109 → `startKeepAlive()`

### `app/static/home/menus.js`

- `copyText()` L10 → `toast()`
- `toast()` L29
- `openMenu()` L44 → `closeMenu()`
- `closeMenu()` L69
- `opensHere()` L81
- `openApp()` L88 → `toast()`
- `newWindowItem()` L106
- `windowKind()` L108
- `openWindowFor()` L114
- `closeItem()` L118
- `menuFor()` L120 → `openWindowFor()`, `closeItem()`, `newWindowItem()`, `windowKind()`, `menuForItem()`
- `menuForItem()` L133 → `newWindowItem()`, `openApp()`, `toast()`
- `onContextMenu()` L181 → `menuFor()`, `openMenu()`
- `onPressStart()` L193 → `menuFor()`, `openMenu()`
- `onPressMove()` L206 → `closeMenu()`
- `onPressEnd()` L224
- `onPressClick()` L226
- `confirmLogout()` L233

### `app/static/home/rearrange.js`

- `arranging()` L11
- `startArranging()` L13
- `stopArranging()` L17
- `sortable()` L24
- `mergeZone()` L38
- `holdOver()` L46 → `clearMerge()`
- `clearMerge()` L56
- `overDock()` L63
- `dropOnDock()` L68
- `onSortDown()` L74 → `arranging()`, `sortable()`
- `onSortMove()` L82 → `edgeTurn()`, `holdOver()`, `mergeZone()`, `clearMerge()`, `moveBefore()`, `beginDrag()`, `overDock()`
- `edgeTurn()` L116 → `turnWhileDragging()`
- `turnWhileDragging()` L125
- `dropAcrossPages()` L142 → `collectionOrder()`, `placeApp()`
- `beginDrag()` L148
- `moveBefore()` L167
- `onSortUp()` L184 → `clearMerge()`, `dropOnDock()`, `overDock()`, `dropAcrossPages()`, `saveArrangement()`
- `onSortClick()` L208 → `arranging()`
- `placeApp()` L217
- `collectionDialog()` L242 → `placeApp()`
- `collectionOrder()` L270
- `saveArrangement()` L275 → `collectionOrder()`

### `app/static/home/search.js`

- `openSearch()` L20 → `renderResults()`
- `closeSearch()` L27
- `toggleSearch()` L28 → `closeSearch()`, `openSearch()`
- `lookSoon()` L40 → `renderResults()`
- `searchFit()` L60
- `searchApps()` L69 → `searchFit()`
- `searchDay()` L76
- `searchInside()` L82 → `searchDay()`
- `searchLooks()` L100
- `renderResults()` L118 → `searchInside()`, `searchApps()`, `searchFit()`, `searchLooks()`, `select()`, `runResult()`
- `select()` L149
- `runResult()` L158 → `closeSearch()`, `webSearch()`, `openInside()`
- `openInside()` L172
- `webSearch()` L182

### `app/static/home/start.js`

- `refresh()` L6
- `startRefresh()` L37 → `stopRefresh()`, `refresh()`
- `stopRefresh()` L41
- `platformKey()` L48

### `app/static/iptv.js`

- `ltGet()` L28
- `ltPost()` L34
- `openIptv()` L43 → `ltBuild()`, `ltLoad()`
- `toggleIptv()` L48 → `openIptv()`
- `closeIptv()` L49 → `ltStop()`
- `ltBuild()` L54 → `ltRender()`
- `ltLoad()` L80 → `ltGet()`, `ltSide()`, `ltRender()`
- `ltReady()` L105 → `ltLoad()`
- `ltGroups()` L111
- `ltSide()` L117 → `ltGroups()`
- `ltShow()` L135 → `ltSide()`, `ltRender()`
- `ltVisible()` L144
- `ltRender()` L152 → `ltPlaylistsPage()`, `ltVisible()`
- `ltTile()` L171 → `ltPost()`, `ltSide()`, `ltPlay()`
- `ltHls()` L204
- `ltTune()` L222 → `ltHls()`
- `ltPlay()` L246 → `ltStop()`, `ltTune()`
- `ltStop()` L268
- `ltKeys()` L280 → `ltStop()`, `ltPlay()`
- `ltPlaylistsPage()` L294 → `ltPost()`, `ltLoad()`

### `app/static/journal-lock.js`

- `jlCan()` L22
- `jlOpen()` L23
- `jlTo64()` L24
- `jlFrom64()` L25
- `jlRandom()` L26
- `jlFromWords()` L31
- `jlWrap()` L35 → `jlFromWords()`, `jlRandom()`, `jlTo64()`
- `jlUnwrap()` L40 → `jlFrom64()`, `jlFromWords()`
- `jlUse()` L44
- `jlSeal()` L46 → `jlRandom()`, `jlTo64()`
- `jlUnseal()` L52 → `jlFrom64()`
- `jlUnlock()` L60 → `jlUnwrap()`, `jlUse()`, `jlRead()`
- `jlRead()` L70 → `jlOpen()`, `jlUnseal()`
- `jlKeep()` L83
- `jlBody()` L84
- `jlLine()` L85 → `jlBody()`
- `jlSearch()` L89 → `jlBody()`
- `jlLockAll()` L100
- `jlLockNow()` L111 → `jlLockAll()`
- `jlWatch()` L112 → `jlLockNow()`
- `jlMenu()` L117 → `jlPartItems()`
- `jlPlain()` L122
- `jlPartItems()` L123 → `jlLockPart()`, `jlPlain()`, `jlChange()`, `jlFinish()`, `jlMany()`
- `jlMany()` L129
- `jlSealAll()` L137 → `jlPlain()`, `jlSeal()`, `jlUnseal()`
- `jlSealed()` L157 → `jlMany()`
- `jlLockPart()` L163 → `jlCan()`, `jlBox()`, `jlForm()`, `jlPhraseWrong()`, `jlRandom()`, `jlWrap()`, `jlUnwrap()`, `jlUse()`, `jlSealAll()`, `jlSealed()`
- `jlFinish()` L186 → `jlCan()`, `jlOpen()`, `jlUnlockDialog()`, `jlMany()`, `jlPlain()`, `jlSealAll()`, `jlSealed()`
- `jlBox()` L196
- `jlAsk()` L199 → `jlCan()`, `jlBox()`, `jlUnlock()`
- `jlUnlockDialog()` L217 → `jlAsk()`
- `jlPhraseWrong()` L226
- `jlForm()` L231
- `jlPartDialog()` L253 → `jlBox()`, `jlCan()`, `jlForm()`, `jlPhraseWrong()`, `jlRandom()`, `jlUse()`, `jlWrap()`
- `jlChange()` L268 → `jlCan()`, `jlBox()`, `jlForm()`, `jlPhraseWrong()`, `jlUnwrap()`, `jlWrap()`

### `app/static/journal-numbers.js`

- `jnButton()` L9
- `jnShow()` L14
- `jnMany()` L27
- `jnBars()` L29
- `jnDraw()` L31 → `jnLocked()`, `jnYear()`, `jnMany()`, `jnBars()`
- `jnLocked()` L51
- `jnYear()` L54 → `jnMany()`

### `app/static/journal.js`

- `openJournal()` L25 → `jrBuild()`, `jrLoad()`
- `jrToday()` L31 → `openJournal()`, `jrDay()`, `jrNew()`
- `openJournalAt()` L36 → `openJournal()`, `jrAll()`, `jrOpen()`
- `toggleJournal()` L41 → `openJournal()`
- `closeJournal()` L42 → `jrSave()`
- `jrBuild()` L44 → `jrSearch()`, `jrStep()`, `jrSave()`, `jrLoad()`
- `jrQuery()` L78
- `jrPost()` L79
- `jrLoad()` L81 → `jrAll()`, `jrOpen()`, `jrRead()`, `jrQuery()`, `jrStartPage()`, `jrSide()`, `jrRows()`, `jrShell()`
- `jrStartPage()` L106 → `jrChoose()`
- `jrPickFolder()` L115 → `jrChoose()`
- `jrChoose()` L119 → `jrSave()`, `jrPost()`, `jrLoad()`
- `jrParts()` L130
- `jrWith()` L131
- `jrAll()` L132
- `jrList()` L134 → `jrAll()`, `jrParts()`
- `jrDay()` L138
- `jrAsDate()` L139
- `jrTitle()` L140 → `jrAsDate()`
- `jrSide()` L147 → `jrDay()`, `jrNew()`, `jrPartMenu()`, `jrAll()`, `jrMonth()`
- `jrPick()` L163 → `jrSide()`, `jrRows()`
- `jrPartMenu()` L172 → `jrPartDelete()`
- `jrPartDelete()` L175 → `jrDeletePart()`
- `jrDeletePart()` L176 → `jrSave()`, `jrLoad()`, `jrRead()`
- `jrNewPart()` L184 → `jrPost()`, `jrLoad()`
- `jrMonth()` L195 → `jrParts()`, `jrDay()`, `jrWith()`, `jrNew()`, `jrOpen()`
- `jrSearch()` L220 → `jrQuery()`, `jrSide()`, `jrRows()`
- `jrShell()` L236 → `jrMoreButton()`, `jrRows()`, `jrRead()`
- `jrMoreButton()` L243 → `jrPartDelete()`
- `jrRows()` L248 → `jrList()`, `jrParts()`, `jrTitle()`, `jrMenu()`, `jrAsDate()`
- `jrMenu()` L268 → `jrSave()`, `jrDelete()`
- `jrDelete()` L272 → `jrTitle()`, `jrLoad()`, `jrRead()`
- `jrNext()` L283 → `jrList()`
- `jrStep()` L287 → `jrNext()`, `jrOpen()`
- `jrOpen()` L293 → `jrSave()`, `jrAsDate()`, `jrRows()`, `jrRead()`, `jrQuery()`
- `jrFront()` L321
- `jrRead()` L323 → `jrAll()`, `jrRows()`, `jrSave()`, `jrNext()`, `jrStep()`, `jrMenu()`, `jrTitle()`, `jrEditor()`, `jrFront()`, `jrCtx()`
- `jrCtx()` L361 → `jrAll()`, `jrOpen()`
- `jrEditor()` L389 → `jrFront()`, `jrSave()`, `jrState()`, `jrDone()`
- `jrState()` L398
- `jrEdit()` L399 → `jrRead()`
- `jrDone()` L407 → `jrSave()`, `jrLoad()`, `jrRead()`
- `jrSave()` L416 → `jrState()`
- `jrKeepMine()` L440 → `jrQuery()`, `jrSave()`
- `jrNew()` L452 → `jrSave()`, `jrParts()`, `jrMake()`
- `jrMake()` L461 → `jrOpen()`, `jrAsDate()`, `jrLoad()`, `jrAll()`

### `app/static/keyboard.js`

- `topLayer()` L34
- `visible()` L44
- `focusables()` L53
- `focusItem()` L58
- `focusStart()` L67 → `focusables()`, `focusItem()`
- `center()` L83
- `nearest()` L86 → `center()`
- `turnPage()` L109 → `topLayer()`
- `pageAcross()` L117 → `focusItem()`
- `moveFocus()` L133 → `topLayer()`, `focusables()`, `focusStart()`, `nearest()`, `center()`, `pageAcross()`, `focusItem()`
- `moveArranged()` L150
- `menuForFocused()` L170
- `typing()` L181
- `caretAtStart()` L188

### `app/static/keys.js`

- `keysOf()` L59
- `keyWhat()` L60
- `keyWritten()` L63
- `keyPress()` L77
- `keyShown()` L86
- `keysShown()` L87 → `keysOf()`
- `keyHint()` L89 → `keysShown()`
- `keyTitle()` L91 → `keyHint()`
- `keysSet()` L97 → `keyTitle()`
- `keyScope()` L104
- `keysSave()` L138 → `keysSet()`
- `keyRefused()` L153 → `keyShown()`
- `keyboardHelp()` L161 → `keysSave()`, `keyWritten()`, `keyRefused()`, `keysOf()`, `keyShown()`, `keysShown()`, `keyWhat()`

### `app/static/links-page.js`

- `lpKey()` L19
- `openLinks()` L21 → `lpBuild()`, `lpLoad()`
- `closeLinks()` L26
- `lpBuild()` L28
- `lpTake()` L42 → `lpKey()`
- `lpLoad()` L52 → `lpDraw()`, `lpTake()`
- `lpShown()` L64
- `lpDraw()` L66 → `lpUnmatch()`, `lpSubject()`, `lpList()`, `lpSubjects()`
- `lpChips()` L86 → `lpDraw()`
- `lpHubs()` L100 → `lpKey()`
- `lpAbout()` L108 → `lpKey()`
- `lpAhead()` L115
- `lpDays()` L122
- `lpWhen()` L123 → `lpDays()`
- `lpDate()` L124
- `lpSubjects()` L126 → `lpAbout()`, `lpAhead()`, `lpDays()`, `lpHubs()`, `lpWhen()`, `lpKey()`, `lpDate()`
- `lpSubject()` L140 → `lpAbout()`, `lpAhead()`, `lpKey()`, `lpLoad()`, `lpDate()`, `lpDays()`, `lpWhen()`
- `lpList()` L156 → `lpShown()`, `lpLoad()`
- `lpUnmatch()` L182 → `lpLoad()`

### `app/static/links.js`

- `lkZone()` L14
- `lkName()` L15
- `lkEvent()` L18
- `lkTask()` L19
- `lkPerson()` L21
- `lkNote()` L22 → `lkName()`
- `lkFile()` L23 → `lkName()`, `lkNote()`
- `lkDocument()` L24
- `lkPlace()` L25
- `lkPhoto()` L26
- `lkMail()` L28
- `lkGet()` L34
- `lkSend()` L40
- `lkOpen()` L48 → `lkGet()`, `lkZone()`, `lkName()`
- `lkRow()` L62
- `lkSection()` L77 → `lkGet()`, `lkOpen()`, `lkRow()`, `lkSend()`, `lkPick()`
- `lkDialog()` L98 → `lkSection()`
- `lkInside()` L117 → `lkGet()`, `lkZone()`
- `lkPick()` L120 → `lkMail()`, `lkSend()`, `lkRow()`

### `app/static/lookback.js`

- `lbAsk()` L15
- `lbDay()` L16
- `lbFill()` L35 → `lbAsk()`, `lbOfferPlaces()`
- `lbBeside()` L50 → `lbFill()`
- `lbMonday()` L63
- `lbPlus()` L64
- `openWeek()` L66 → `lbMonday()`, `lbWeek()`
- `lbWeek()` L80 → `lbPlus()`, `lbFill()`, `lbComing()`
- `lbComing()` L93 → `lbDay()`
- `lbOfferPlaces()` L114
- `lbConnect()` L122 → `lbWeek()`

### `app/static/luna/bases.js`

- `mdBase()` L18 → `baseRows()`, `baseCards()`, `baseTable()`
- `baseRows()` L43 → `baseFile()`, `baseFilter()`, `baseValue()`, `baseCompare()`
- `baseFile()` L69
- `baseFilter()` L80 → `baseEval()`, `baseTruthy()`
- `baseTruthy()` L92
- `baseCompare()` L94
- `baseValue()` L103 → `baseEval()`
- `baseTokens()` L109
- `baseEval()` L122 → `baseTokens()`, `baseCall()`, `baseMethod()`, `baseResolve()`, `baseProp()`, `baseTruthy()`, `baseArith()`, `baseCompare()`, `baseDateish()`
- `baseResolve()` L212 → `baseProp()`
- `baseProp()` L229
- `baseMethod()` L236 → `baseResolve()`
- `baseCall()` L261 → `baseResolve()`, `baseTruthy()`, `baseDateish()`
- `baseDuration()` L278
- `baseDateish()` L285
- `baseArith()` L292 → `baseDateish()`, `baseDuration()`
- `baseColumns()` L302
- `baseLabel()` L309
- `baseCell()` L316 → `baseValue()`, `baseShown()`
- `baseShown()` L328
- `baseTable()` L336 → `baseColumns()`, `baseLabel()`, `baseOwn()`, `baseKind()`, `baseCell()`, `baseWritable()`
- `baseOwn()` L352
- `baseKindOf()` L359
- `baseKind()` L360
- `baseTyped()` L367
- `baseWritable()` L376 → `baseKindOf()`, `baseAt()`, `baseTyped()`, `baseShown()`, `baseSettle()`
- `baseAt()` L467
- `baseSettle()` L470
- `baseCards()` L478 → `baseColumns()`, `baseValue()`, `baseCell()`, `baseLabel()`

### `app/static/luna/editing.js`

- `mdSourceKeys()` L7 → `mdCompleteKeys()`
- `mdComplete()` L48 → `mdCompleteClose()`, `mdCompleteDraw()`
- `mdCompleteDraw()` L70 → `mdCompletePick()`
- `mdCompleteKeys()` L78 → `mdCompleteDraw()`, `mdCompletePick()`, `mdCompleteClose()`
- `mdCompletePick()` L90 → `mdCompleteClose()`
- `mdCompleteClose()` L98
- `mdFilesFrom()` L111
- `mdPasteFiles()` L125 → `mdAttachmentDir()`, `mdLineEnd()`, `mdFileName()`, `mdUpload()`, `mdDirty()`
- `mdFileName()` L176
- `mdLineEnd()` L186
- `mdUpload()` L193
- `mdAttachmentDir()` L208
- `mdDirty()` L220 → `mdSave()`
- `mdSave()` L229 → `mdCreate()`
- `mdSaveAll()` L263 → `mdSave()`
- `mdCreate()` L267
- `mdNewNote()` L280 → `mdNewNoteDir()`, `mdCreate()`
- `mdNewNoteDir()` L292
- `mdNewFolder()` L299
- `mdRename()` L312 → `mdSaveAll()`
- `mdRenameDialog()` L339 → `mdRename()`
- `mdMoveDialog()` L347
- `mdDelete()` L363

### `app/static/luna/flow.js`

- `mdLiveCRLF()` L23
- `mdFlow()` L26 → `mdFlowMake()`
- `mdFlowStop()` L34
- `mdFlowOf()` L41
- `mfParts()` L52
- `mfLineKind()` L96
- `mfMk()` L110
- `mfTxt()` L111
- `mfTok()` L112
- `mfInline()` L120 → `mfTxt()`, `mfMk()`, `mfTok()`
- `mfLine()` L161 → `mfLineKind()`, `mfMk()`, `mfInline()`
- `mdFlowMake()` L184
- `plan()` L209 → `mfParts()`, `mfLine()`, `widget()`
- `widget()` L223
- `draw()` L234 → `plan()`
- `posOf()` L264
- `selection()` L283 → `posOf()`
- `domPoint()` L294
- `setCaret()` L311 → `activate()`, `domPoint()`
- `activate()` L322
- `follow()` L346 → `activate()`, `selection()`
- `rest()` L356 → `selection()`, `activate()`
- `wake()` L367 → `setCaret()`
- `mouseAt()` L378
- `setText()` L401 → `selection()`, `draw()`, `setCaret()`
- `change()` L418 → `setText()`
- `back()` L423 → `selection()`, `setText()`
- `.load()` L634 → `mdLiveCRLF()`
- `.stop()` L643

### `app/static/luna/folders.js`

- `mdFolderThere()` L6
- `mdCrumbs()` L11 → `mdFolderNote()`, `mdFileHome()`, `mdUpNote()`, `mdOpenFolder()`
- `mdFolderNote()` L45
- `mdUpNote()` L55 → `mdFolderNote()`
- `mdFileHome()` L67
- `mdOpenFolder()` L76
- `mdFolderItems()` L99
- `mdFolderSig()` L105 → `mdFolderItems()`
- `mdFolderView()` L110 → `mdFolderThere()`, `mdFolderItems()`, `mdFolderSig()`, `mdCrumbs()`, `mdOpenFolder()`
- `mdFileView()` L178 → `mdCrumbs()`

### `app/static/luna/graph.js`

- `mdGraph()` L10 → `groupTest()`
- `tick()` L48
- `fit()` L84
- `draw()` L100
- `frame()` L144 → `tick()`, `fit()`, `draw()`
- `nodeAt()` L154
- `groupTest()` L216

### `app/static/luna/insert.js`

- `mdEditorAt()` L21
- `mdHold()` L46
- `mdPut()` L61
- `mdWrap()` L80 → `mdPut()`
- `mdLines()` L89 → `mdPut()`
- `mdInsertHooks()` L163 → `mdSwapEmbed()`, `mdInsertMenu()`
- `mdInsertMenu()` L216 → `mdHold()`, `mdEditorAt()`, `mdPut()`, `mdInsertPalette()`
- `mdInsertButton()` L247 → `mdInsertMenu()`
- `mdInsertPalette()` L261 → `mdHold()`
- `mdTableDialog()` L306 → `mdHold()`, `mdPut()`
- `mdNewPage()` L336 → `mdHold()`, `mdPut()`
- `mdPickFiles()` L357 → `mdHold()`
- `mdNoteLink()` L373 → `mdHold()`, `mdPut()`
- `mdFootnote()` L409 → `mdPut()`
- `mdSwapEmbed()` L424
- `mdVaultFilePick()` L447 → `mdHold()`, `mdPut()`

### `app/static/luna/note.js`

- `mdRenderMain()` L7 → `mdNoteView()`
- `mdNoteView()` L27 → `mdSetMode()`, `mdNoteMenu()`, `mdLiveNote()`, `mdCtx()`, `mdWireEditor()`, `mdOpensAtEnd()`, `mdCaretToLine()`, `mdFit()`, `mdNoteDrops()`
- `mdOpensAtEnd()` L95
- `mdLiveNote()` L106 → `mdCtx()`, `mdWireEditor()`, `mdOpensAtEnd()`, `mdNoteDrops()`
- `mdWireEditor()` L159
- `mdNoteDrops()` L179
- `mdFit()` L194
- `mdCaretToLine()` L199
- `mdSetMode()` L208 → `mdRenderMain()`
- `mdFocus()` L220
- `mdNoteMenu()` L233 → `mdFocus()`
- `mdCtx()` L249 → `mdFollow()`, `mdVaultEmbed()`
- `mdFollow()` L274 → `mdScrollToHeading()`
- `mdEmbedTools()` L296 → `mdUnembed()`
- `mdEmbedBlock()` L324
- `mdUnembed()` L334 → `mdEmbedBlock()`, `mdRenderMain()`
- `mdPdfJs()` L371
- `mdPdfDrawn()` L378
- `mdPdfPages()` L381 → `mdPdfJs()`
- `mdScrollToHeading()` L475
- `mdVaultEmbed()` L485 → `mdEmbedTools()`, `mdPdfDrawn()`, `mdPdfPages()`, `mdText()`
- `mdText()` L536

### `app/static/luna/panels.js`

- `mdRenderRight()` L7
- `mdSwitcher()` L45
- `mdDate()` L89
- `mdDailyNote()` L99 → `mdDate()`, `mdFill()`
- `mdFill()` L117 → `mdDate()`
- `mdInsertTemplate()` L123 → `mdFill()`
- `mdOpenGraph()` L145
- `mdGraphView()` L157 → `mdGraphData()`
- `mdGraphData()` L173
- `mdBaseView()` L209 → `mdBaseCtx()`
- `mdBaseCtx()` L223
- `mdPutProperty()` L240 → `mdWriteProperty()`
- `mdWriteProperty()` L258

### `app/static/luna/vaults.js`

- `mdIsNote()` L25
- `mdNoteName()` L26
- `mdFolderOf()` L27
- `mdFull()` L28
- `mdSetting()` L29
- `mdTab()` L30
- `mdRel()` L31
- `mdNorm()` L32
- `mdResolve()` L39 → `mdFolderOf()`, `mdNorm()`
- `mdLinkTo()` L62 → `mdSetting()`, `mdFolderOf()`, `mdRelative()`, `mdNoteName()`
- `mdRelative()` L75
- `openLuna()` L87 → `mdWelcome()`, `mdLoadVault()`, `mdRel()`
- `toggleLuna()` L100 → `openLuna()`
- `mdLoadVault()` L102 → `mdIndex()`, `mdApplyLook()`, `mdTab()`, `mdRefreshIndex()`
- `mdRefreshIndex()` L131 → `mdIndex()`, `mdTab()`
- `mdNotesOf()` L151 → `mdIsNote()`, `mdResolve()`
- `mdIndex()` L168 → `mdNotesOf()`
- `mdApplyLook()` L183 → `mdSetting()`
- `mdWelcome()` L192
- `mdCreateVault()` L209 → `mdPost()`, `mdLoadVault()`, `openLuna()`
- `mdOpenFolderVault()` L218 → `mdPost()`, `openLuna()`, `mdLoadVault()`
- `mdPost()` L228
- `mdVaultMenu()` L237 → `mdLoadVault()`, `mdPost()`, `openLuna()`

### `app/static/luna/window.js`

- `mdBuild()` L6 → `mdPane()`, `mdToggleRight()`
- `closeLuna()` L53
- `mdKeys()` L58 → `mdPane()`
- `mdToggleRight()` L83
- `mdPane()` L89 → `mdRenderSide()`
- `mdDrawAll()` L95 → `mdRenderSide()`, `mdRenderTabs()`
- `mdRenderSide()` L104 → `mdTree()`, `mdSearchPane()`, `mdTagsPane()`
- `mdTree()` L127 → `mdFolderMenu()`, `mdDragRow()`, `mdOpen()`, `mdFileMenu()`, `mdMoveInto()`
- `mdDragRow()` L177 → `mdMoveInto()`
- `mdMoveInto()` L189
- `mdFileMenu()` L194 → `mdOpen()`
- `mdFolderMenu()` L206
- `mdSearchPane()` L217 → `mdHitRow()`
- `mdHitRow()` L240 → `mdOpen()`
- `mdTagsPane()` L260 → `mdSearchFor()`
- `mdSearchFor()` L269 → `mdPane()`
- `mdNewTab()` L276
- `mdOpen()` L283 → `mdNewTab()`, `mdWent()`, `mdActivate()`
- `mdLoc()` L310
- `mdLocThere()` L311
- `mdWent()` L313 → `mdLoc()`
- `mdNav()` L318 → `mdLocThere()`, `mdNewTab()`, `mdLoc()`, `mdActivate()`
- `mdActivate()` L336 → `mdKeepTabs()`, `mdRenderTabs()`, `mdRenderSide()`, `mdLoadTab()`
- `mdKeepTabs()` L350
- `mdCloseTab()` L354 → `mdKeepTabs()`, `mdDrawAll()`, `mdLoadTab()`
- `mdRenderTabs()` L365 → `mdTabName()`, `mdCloseTab()`
- `mdTabName()` L379
- `mdLoadTab()` L385 → `mdRenderTabs()`

### `app/static/mail-make.js`

- `mlRef()` L9
- `mlWhenAbout()` L10
- `mlLinkTo()` L13
- `mlMakeEvent()` L18 → `mlWhenAbout()`, `mlLinkTo()`
- `mlMakeTask()` L32 → `mlWhenAbout()`, `mkTask()`, `mlLinkTo()`
- `mkTask()` L41
- `mlToDocuments()` L74
- `mlMakeItems()` L84 → `mlMakeEvent()`, `mlMakeTask()`
- `mlFileMenu()` L87 → `mlFileLink()`, `mlRef()`, `mlToDocuments()`
- `mlFileLink()` L90 → `mlRef()`

### `app/static/mail.js`

- `mlApi()` L56
- `mlPost()` L62 → `mlApi()`
- `mlQuery()` L63
- `mlAbout()` L64 → `mlQuery()`
- `openMail()` L68 → `mlBuild()`, `mlLoad()`, `mlRefresh()`
- `toggleMail()` L74 → `openMail()`
- `mlGoTo()` L77 → `mlBuild()`, `mlApi()`, `mlSide()`, `mlSay()`, `mlLoadFolders()`, `mlPickFolder()`, `mlOpen()`
- `mlBuild()` L97 → `mlSearch()`, `mlCloseMessage()`, `mlRefresh()`
- `mlLoad()` L120 → `mlSay()`, `mlApi()`, `mlAccountsPage()`, `mlSide()`, `mlPickAccount()`
- `mlSay()` L131
- `mlPickAccount()` L141 → `mlSide()`, `mlSay()`, `mlLoadFolders()`, `mlAccountsPage()`, `mlPickFolder()`
- `mlLoadFolders()` L161 → `mlApi()`, `mlQuery()`, `mlSide()`
- `mlSide()` L171 → `mlDropOn()`
- `mlPickFolder()` L201 → `mlSide()`, `mlShell()`, `mlFirstPage()`
- `mlSearch()` L209 → `mlSide()`, `mlShell()`, `mlFirstPage()`
- `mlShell()` L218 → `mlRefresh()`, `mlMore()`, `mlRender()`
- `mlPage()` L232 → `mlApi()`, `mlListUrl()`, `mlAbout()`
- `mlListUrl()` L242 → `mlQuery()`
- `mlFirstPage()` L244 → `mlPage()`, `mlRows()`
- `mlMore()` L263 → `mlPage()`, `mlFirstPage()`, `mlRows()`
- `mlRefresh()` L285 → `mlLoadFolders()`, `mlPage()`, `mlFirstPage()`, `mlRows()`
- `mlWhen()` L305
- `mlWho()` L313
- `mlRows()` L315 → `mlWho()`, `mlWhen()`, `mlToggle()`, `mlMenu()`
- `mlOlder()` L346 → `mlMore()`, `mlRows()`
- `mlOpen()` L355 → `mlRows()`, `mlRender()`, `mlAbout()`, `mlApi()`, `mlGoOn()`, `mlIsDraft()`, `mlSeen()`
- `mlIsDraft()` L376
- `mlCloseMessage()` L377 → `mlRows()`
- `mlHere()` L388
- `mlMenu()` L390 → `mlHere()`, `mlOpen()`, `mlSeen()`, `mlMark()`, `mlMoveItems()`, `mlDelete()`, `mlForever()`
- `mlMoveItems()` L403 → `mlMove()`
- `mlForever()` L406
- `mlDelete()` L410 → `mlForever()`, `mlTake()`
- `mlMove()` L416 → `mlTake()`
- `mlDraggable()` L423 → `mlHere()`, `mlAbout()`, `mlRows()`
- `mlDropOn()` L439 → `mlMove()`
- `mlTake()` L456 → `mlAbout()`, `mlPost()`, `mlRefresh()`, `mlSide()`, `mlRender()`, `mlFirstPage()`, `mlRows()`
- `mlCopies()` L501
- `mlMark()` L504 → `mlPost()`, `mlCopies()`, `mlRows()`, `mlShowMark()`
- `mlShowMark()` L519
- `mlToggle()` L528 → `mlShowMark()`, `mlHere()`, `mlMark()`
- `mlSeen()` L535 → `mlPost()`, `mlCopies()`, `mlSide()`, `mlRows()`
- `mlRender()` L548 → `mlMark()`, `mlShowMark()`, `mlAnswer()`, `mlSeen()`, `mlMoveItems()`, `mlDelete()`, `mlForever()`, `mlWhen()`, `mlAbout()`, `mlIsDraft()`, +3
- `mlFrame()` L610 → `mlAbout()`
- `mlLinked()` L631
- `mlPeople()` L654
- `mlSame()` L655
- `mlCompose()` L657 → `mlRehome()`, `mlPutAway()`, `mlSame()`, `mlSide()`, `mlComposePage()`
- `mlRehome()` L676 → `mlKeepSoon()`
- `mlAnswer()` L686 → `mlSame()`, `mlWhen()`, `mlPeople()`, `mlCompose()`, `mlWho()`
- `mlGoOn()` L707 → `mlCompose()`, `mlPeople()`
- `mlWritten()` L715 → `mlBase64()`
- `mlKeepSoon()` L722 → `mlKeep()`
- `mlKeep()` L733 → `mlKept()`, `mlPost()`, `mlWritten()`, `mlIsDraft()`, `mlRefresh()`
- `mlPutAway()` L770 → `mlKeep()`
- `mlLeaveCompose()` L779 → `mlPickAccount()`, `mlSide()`, `mlShell()`, `mlFirstPage()`
- `mlComposePage()` L787 → `mlKeepSoon()`, `mlFrom()`, `mlPost()`, `mlLeaveCompose()`, `mlPutAway()`, `mlSend()`
- `mlSend()` L867 → `mlPost()`, `mlWritten()`, `mlLeaveCompose()`, `mlSide()`, `mlKeepSoon()`
- `mlAccountsPage()` L897 → `mlSide()`, `mlPost()`, `mlAccountForm()`
- `mlAccountForm()` L924 → `mlPost()`, `mlPickAccount()`
- … and 4 less-connected functions

### `app/static/markdown.js`

- `yamlBare()` L20
- `yamlParse()` L25 → `yamlBare()`
- `scalar()` L31 → `splitFlow()`
- `splitFlow()` L49
- `block()` L63
- `node()` L77 → `block()`, `scalar()`
- `mdFrontmatter()` L119 → `yamlParse()`
- `yamlScalar()` L129
- `mdSetProperty()` L140 → `yamlScalar()`, `yamlBare()`
- `mdIndent()` L208
- `mdSlug()` L209
- `mdRender()` L213 → `mdFrontmatter()`, `mdProperties()`, `mdBlocks()`, `mdInline()`, `mdSlug()`
- `mdProperties()` L231 → `mdInline()`
- `mdBlocks()` L240 → `mdHtml()`, `mdInline()`, `mdSlug()`, `mdQuote()`, `mdCells()`, `mdList()`, `mdSoloEmbed()`
- `mdShowable()` L362
- `mdSoloEmbed()` L363 → `mdShowable()`
- `mdCells()` L374
- `mdQuote()` L391 → `mdInline()`
- `mdList()` L407 → `mdIndent()`, `startsLikeBlock()`, `mdInline()`
- `startsLikeBlock()` L450
- `mdInline()` L487
- `mdLink()` L526 → `mdInline()`
- `mdEmbed()` L544 → `mdLink()`
- `mdHtml()` L585 → `mdHtmlNodes()`
- `mdHtmlNodes()` L590 → `mdHtmlElement()`
- `mdHtmlElement()` L610 → `mdHtmlStyle()`, `mdHtmlSrc()`
- `mdHtmlSrc()` L654
- `mdHtmlStyle()` L664
- `mdInlineHtml()` L677 → `mdHtmlElement()`, `mdInline()`

### `app/static/menubar.js`

- `dndOn()` L27
- `mbButton()` L50
- `mbBuild()` L58 → `mbButton()`, `mbLogoItems()`, `mbMenu()`, `mbAppItems()`, `mbWindowItems()`, `mbHelpItems()`, `mbLyricsBox()`, `mbSpaces()`, `mbCloseAll()`, `ccToggle()`, +4
- `mbTick()` L80
- `mbUpdate()` L98 → `mbSpacesShow()`, `ncOpen()`
- `landRail()` L116 → `mbTick()`, `mbUpdate()`, `landMenu()`, `mbLogoItems()`, `ccClose()`, `ncToggle()`, `mbCloseAll()`, `ccToggle()`, `ncClose()`
- `landMenu()` L136 → `ccClose()`, `ncClose()`
- `mbLyricsOn()` L150
- `mbLyricsBox()` L152 → `mbCloseAll()`
- `mbLyricsLoad()` L159 → `mbLyricsShow()`
- `mbLyricsShow()` L174 → `mbLyricsOn()`
- `setMenuLyrics()` L197 → `mbLyricsShow()`
- `mbMenu()` L205 → `ccClose()`, `ncClose()`
- `mbCloseAll()` L216 → `ccClose()`, `ncClose()`
- `mbLogoItems()` L222
- `mbAppItems()` L235
- `mbWindowItems()` L249
- `mbHelpItems()` L259
- `mbSpaces()` L268 → `mbCloseAll()`
- `mbSpacesShow()` L275
- `ccOpen()` L288
- `ccClose()` L289 → `ccOpen()`
- `ccToggle()` L294 → `ccClose()`, `ccOpen()`, `ncClose()`, `ccRender()`
- `ccRow()` L311
- `ccTile()` L317
- `ccSlider()` L326
- `ccRender()` L335 → `ccNowPlaying()`, `ccRow()`, `ccClose()`, `ccTile()`, `dndOn()`, `ccSlider()`, `ccSystem()`
- `ccNowPlaying()` L369 → `ccPodcastPlaying()`, `ccClose()`
- `ccPodcastPlaying()` L390 → `ccClose()`
- `ccSystem()` L406 → `ccClose()`
- `ncOpen()` L420
- `ncClose()` L421 → `ncOpen()`, `mbUpdate()`
- `ncToggle()` L430 → `ncClose()`, `ncOpen()`, `ccClose()`, `ncRender()`, `mbUpdate()`
- `ncClear()` L461 → `ncRender()`
- `ncCard()` L470 → `ncClear()`, `ncClose()`
- `ncRender()` L484 → `ncCard()`, `ncWidgets()`
- `ncWidgets()` L513 → `ncClose()`
- `mbWidgetsUpdate()` L537 → `ncOpen()`, `ccOpen()`, `ccSystem()`

### `app/static/month.js`

- `openMonth()` L14 → `moLoad()`
- `moMany()` L29
- `moStart()` L30
- `moDay()` L31
- `moLoad()` L33 → `moStart()`, `moOn()`, `moMany()`, `moGrid()`, `moOften()`, `moWeeks()`
- `moOn()` L58 → `moStart()`
- `moGrid()` L67 → `moOn()`, `moMany()`
- `moOften()` L80 → `moStart()`
- `moWeeks()` L90 → `moDay()`, `moStart()`

### `app/static/music/audio.js`

- `musicPosition()` L7
- `muAction()` L53
- `musicPrevSong()` L58
- `musicMediaNext()` L67 → `muAction()`

### `app/static/music/home.js`

- `musicRecent()` L10
- `musicNoteList()` L29 → `musicSendList()`
- `musicSendList()` L37
- `musicListsFromDevice()` L43 → `musicSendList()`
- `musicHomeView()` L51 → `musicStations()`, `musicRadio()`, `musicNavidromeNote()`, `musicRecent()`
- `musicNavidromeNote()` L71 → `musicSync()`
- `musicSync()` L92
- `musicStations()` L109
- `musicStationCard()` L126 → `musicRadio()`
- `musicRadioView()` L133 → `musicStations()`
- `musicSearchView()` L145 → `musicHomeView()`
- `musicRadioPick()` L173
- `musicRadio()` L231 → `musicRadioPick()`
- `musicRadioMore()` L238 → `musicRadioPick()`

### `app/static/music/library.js`

- `muSong()` L59
- `muIsStation()` L60
- `muNorm()` L61
- `muArtists()` L62
- `muCurrent()` L63
- `muUrl()` L64 → `muIsStation()`, `muSong()`
- `muCover()` L66 → `muSong()`
- `muTime()` L68
- `muLength()` L76 → `muSong()`
- `muCount()` L83
- `muShuffled()` L85
- `musicLoad()` L96 → `musicMessage()`, `musicIndex()`
- `musicIndex()` L124 → `muNorm()`
- `musicMessage()` L171

### `app/static/music/mini.js`

- `musicMiniView()` L10 → `musicMini()`, `muVolumeSettable()`, `miniLook()`, `musicMiniUpdate()`
- `muVolumeSettable()` L67
- `musicMini()` L74 → `miniSwitch()`, `musicMiniUpdate()`
- `miniSwitch()` L86 → `miniRestore()`
- `miniRestore()` L106
- `miniLook()` L123
- `musicMiniUpdate()` L153 → `musicMiniTime()`
- `musicMiniTime()` L189

### `app/static/music/pieces.js`

- `musicArt()` L6
- `musicButton()` L18
- `musicIconButton()` L24
- `musicHead()` L30
- `musicPlayButtons()` L35 → `musicButton()`
- `musicCard()` L44
- `musicAlbumCard()` L56 → `musicCard()`, `musicArt()`
- `musicArtistCard()` L64 → `musicCard()`, `musicArt()`
- `musicListArt()` L73 → `musicArt()`
- `musicListCard()` L80 → `musicCard()`, `musicListArt()`
- `musicShelf()` L87
- `musicVirtual()` L99

### `app/static/music/playing.js`

- `musicPlayList()` L6 → `musicStart()`
- `musicStart()` L30 → `musicNowPlaying()`
- `musicToggle()` L62 → `musicStart()`
- `musicNext()` L73 → `musicStart()`, `musicBarUpdate()`
- `musicPrev()` L84 → `musicStart()`
- `musicPlayNext()` L91 → `musicPlayList()`
- `musicAddToQueue()` L103 → `musicPlayList()`
- `musicSetShuffle()` L116 → `musicBarUpdate()`
- `musicCycleRepeat()` L135 → `musicBarUpdate()`
- `musicNowPlaying()` L143 → `musicBarUpdate()`, `musicMarkPlaying()`
- `musicMarkPlaying()` L160
- `musicBar()` L169 → `musicSetShuffle()`, `musicNext()`, `musicBarUpdate()`
- `musicBarUpdate()` L212 → `musicBarTime()`
- `musicBarTime()` L246

### `app/static/music/queue.js`

- `musicSetPanel()` L6 → `musicLyricsLoad()`
- `musicRenderPanel()` L16 → `musicSetPanel()`, `musicLyricsBody()`, `musicLyricsFollow()`
- `musicQueueBody()` L31 → `musicQueueRemove()`, `musicRenderPanel()`
- `musicQueueRemove()` L77 → `musicRenderPanel()`
- `musicParseLyrics()` L85
- `musicLyricsLoad()` L103 → `musicRenderPanel()`, `musicParseLyrics()`
- `musicLyricsBody()` L115
- `musicLyricsFollow()` L137

### `app/static/music/stations.js`

- `musicLoadStations()` L12 → `musicLogosWatch()`, `musicSetStations()`
- `musicSetStations()` L17
- `musicLogosWatch()` L29 → `musicSetStations()`
- `muStationIds()` L45
- `musicPlayStation()` L47 → `muStationIds()`
- `musicStationArt()` L54 → `musicLogoFull()`
- `musicLogoFull()` L74
- `musicNetCard()` L92 → `musicStationArt()`, `musicNetMenu()`, `musicPlayStation()`
- `musicStationMove()` L102 → `musicStationsPost()`, `muStationIds()`, `musicSaveSoon()`
- `musicStationOrder()` L118 → `musicStationMove()`
- `musicNetMenu()` L150 → `musicStationMove()`, `musicPlayStation()`, `musicStationRename()`, `musicStationRemove()`
- `musicStationsPost()` L162 → `musicSetStations()`, `musicLogosWatch()`
- `musicStationRename()` L174 → `musicStationsPost()`
- `musicStationRemove()` L192 → `musicHlsStop()`, `musicStationsPost()`, `musicSaveSoon()`
- `musicStationDialog()` L206 → `musicStationsPost()`
- `musicStationFile()` L250 → `musicStationsPost()`, `musicPlayStation()`
- `musicStationWatch()` L265
- `musicStationError()` L284 → `musicStationHls()`
- `musicStationHls()` L296 → `musicHlsStop()`
- `musicHlsStop()` L323
- `musicSave()` L332
- `musicSaveSoon()` L343
- `musicRestore()` L349
- `playSong()` L378 → `musicHlsStop()`
- `musicPlayListFile()` L400 → `musicStationFile()`

### `app/static/music/views.js`

- `musicSorted()` L9
- `musicTable()` L27 → `musicRow()`, `musicTableEvents()`
- `musicRow()` L40 → `musicFavButton()`
- `musicTableEvents()` L56 → `musicReorder()`, `musicToggleFavorite()`, `musicIdsMenu()`
- `musicSongsView()` L110 → `musicSorted()`, `musicTable()`
- `musicSetFavorites()` L125
- `musicFavState()` L132
- `musicFavButton()` L140 → `musicFavState()`
- `musicMarkFavorites()` L148 → `musicFavState()`
- `musicFavButtonsFor()` L156
- `musicToggleFavorite()` L165 → `musicFavButtonsFor()`, `musicMarkFavorites()`
- `musicRefresh()` L186
- `musicFavoritesView()` L194 → `musicSorted()`, `musicTable()`
- `musicMostPlayedView()` L212 → `musicTable()`
- `musicGrid()` L228
- `musicAlbumsView()` L252 → `musicGrid()`
- `musicAlbumView()` L267 → `musicIdsMenu()`, `musicDiscs()`, `musicTable()`
- `musicDiscs()` L281 → `musicTable()`
- `musicArtistsView()` L293 → `musicIdsMenu()`
- `musicArtistView()` L318 → `musicSorted()`, `musicTable()`
- `musicPlaylistsView()` L349 → `musicNewList()`
- `musicPlaylistView()` L356 → `musicListMenu()`, `musicRenameList()`, `musicTable()`
- `musicSaveList()` L370
- `musicNewList()` L387 → `musicSaveList()`
- `musicRenameList()` L396 → `musicSaveList()`
- `musicDeleteList()` L403
- `musicAddTo()` L413 → `musicSaveList()`
- `musicListMenu()` L423 → `musicDeleteList()`, `musicRenameList()`
- `musicDropOn()` L435 → `musicAddTo()`
- `musicReorder()` L447 → `musicSaveList()`
- `musicIdsMenu()` L483 → `musicPickList()`, `musicToggleFavorite()`, `musicSaveList()`
- `musicPickList()` L513 → `musicNewList()`, `musicAddTo()`

### `app/static/music/window.js`

- `openMusic()` L6 → `musicBuild()`
- `toggleMusic()` L13 → `openMusic()`
- `mediaKeepsPlaying()` L18
- `closeMusic()` L19 → `mediaKeepsPlaying()`
- `musicBuild()` L25 → `musicSearchBox()`, `musicRenderSide()`
- `musicKeys()` L53
- `musicSearchBox()` L69 → `musicShow()`, `musicNav()`
- `musicRenderSide()` L84 → `musicShow()`
- `musicShow()` L115 → `musicRender()`
- `musicNav()` L129 → `musicRender()`, `musicRenderSide()`
- `musicRender()` L143
- `musicGo()` L165 → `musicShow()`
- `musicAlbumKey()` L166

### `app/static/news.js`

- `nwApi()` L24
- `nwPost()` L30 → `nwApi()`
- `nwDo()` L31 → `nwPost()`
- `nwTry()` L32
- `openNews()` L36 → `nwBuild()`, `nwRefresh()`, `nwLoad()`
- `nwGoTo()` L43 → `openNews()`, `nwOpen()`
- `toggleNews()` L47 → `openNews()`
- `closeNews()` L48
- `nwBuild()` L50 → `nwSearch()`, `nwShut()`, `nwOriginal()`, `nwRead()`, `nwStar()`, `nwStep()`, `nwRefresh()`
- `nwKeep()` L78
- `nwSay()` L80
- `nwLoad()` L85 → `nwSay()`, `nwApi()`, `nwFeeds()`, `nwKnown()`, `nwAllFeeds()`, `nwNoneYet()`, `nwPick()`
- `nwNoneYet()` L97 → `nwSay()`
- `nwFeeds()` L104 → `nwApi()`, `nwSide()`
- `nwAllFeeds()` L109
- `nwKnown()` L110 → `nwAllFeeds()`
- `nwName()` L114 → `nwAllFeeds()`
- `nwIcon()` L122
- `nwSide()` L128 → `nwKeep()`, `nwDo()`, `nwLoad()`, `nwReadAll()`, `nwTry()`, `nwIcon()`, `nwFeedMenu()`
- `nwFeedMenu()` L153 → `nwDo()`, `nwReadAll()`, `nwRefresh()`, `nwTry()`, `nwRemove()`
- `nwRemove()` L162 → `nwDo()`, `nwTry()`, `nwLoad()`
- `nwPick()` L171 → `nwKeep()`, `nwSide()`, `nwShell()`, `nwFirst()`
- `nwSearch()` L179 → `nwSide()`, `nwShell()`, `nwFirst()`
- `nwPlain()` L186
- `nwShell()` L187 → `nwFirst()`, `nwKeep()`, `nwMore()`, `nwName()`, `nwPlain()`, `nwDo()`, `nwReadAll()`, `nwRefresh()`, `nwTry()`, `nwReader()`
- `nwUnreadOnly()` L199 → `nwPlain()`
- `nwUrl()` L200 → `nwUnreadOnly()`
- `nwFirst()` L202 → `nwApi()`, `nwUrl()`, `nwRows()`, `nwConnectPage()`
- `nwMore()` L221 → `nwUnreadOnly()`, `nwApi()`, `nwUrl()`, `nwRows()`
- `nwRefresh()` L241 → `nwApi()`, `nwFeeds()`, `nwUrl()`, `nwRows()`
- `nwWhen()` L255
- `nwRows()` L263 → `nwUnreadOnly()`, `nwAllFeeds()`, `nwWhen()`, `nwMenu()`
- `nwMenu()` L279 → `nwOriginal()`, `nwRead()`, `nwStar()`
- `nwRead()` L286 → `nwRows()`, `nwSide()`, `nwDo()`, `nwTry()`
- `nwStar()` L293 → `nwRows()`, `nwDo()`, `nwTry()`
- `nwReadAll()` L298 → `nwAllFeeds()`, `nwName()`, `nwDo()`, `nwTry()`, `nwFirst()`
- `nwOriginal()` L306
- `nwOpen()` L310 → `nwRead()`, `nwRows()`, `nwReader()`
- `nwShut()` L317 → `nwReader()`, `nwRows()`
- `nwStep()` L318 → `nwOpen()`, `nwMore()`
- `nwBar()` L323 → `nwKeep()`, `nwReader()`, `nwOriginal()`, `nwStar()`, `nwStep()`, `nwRead()`
- `nwReader()` L336 → `nwWhen()`, `nwFrame()`
- `nwFrame()` L351
- `fetchPage()` L355
- `nwAddDialog()` L389 → `nwDo()`, `nwFeeds()`, `nwPick()`, `nwLoad()`, `nwPost()`
- `nwConnectPage()` L425 → `nwSide()`, `nwLoad()`, `nwPost()`, `nwTry()`, `nwPick()`

### `app/static/notepad.js`

- `newNotepadWindow()` L22 → `makePad()`, `setPadFile()`, `showPad()`
- `openNotepad()` L29 → `showPad()`, `makePad()`, `setPadFile()`
- `makePad()` L55 → `closePad()`, `padFileMenu()`, `padViewMenu()`, `setPadDirty()`, `renderPadPreview()`, `padKeys()`, `padStatus()`, `savePad()`, `savePadAs()`, `padOpenFile()`, +2
- `showPad()` L103
- `setPadFile()` L112 → `setPadDirty()`, `renderPadPreview()`
- `setPadDirty()` L125 → `padStatus()`
- `padStatus()` L133
- `padFileMenu()` L140 → `openNotepad()`, `showPad()`, `padOpenFile()`, `savePad()`, `savePadAs()`, `padLoadVault()`, `closePad()`
- `padViewMenu()` L152 → `setPadWrap()`, `setPadMode()`
- `setPadWrap()` L165
- `setPadMode()` L170 → `renderPadPreview()`
- `renderPadPreview()` L182 → `setPadDirty()`, `padMdCtx()`, `continueList()`
- `padMdCtx()` L202 → `normalizePath()`, `padKind()`, `setPadDirty()`
- `normalizePath()` L235
- `padKind()` L244
- `padKeys()` L254 → `setPadDirty()`, `continueList()`, `renderPadPreview()`
- `continueList()` L270
- `savePad()` L290 → `savePadAs()`, `setPadDirty()`
- `savePadAs()` L307 → `filePicker()`, `setPadDirty()`
- `padMayLeave()` L326 → `choiceDialog()`, `savePad()`
- `closePad()` L337 → `padMayLeave()`
- `padOpenFile()` L350 → `filePicker()`, `setPadFile()`, `openNotepad()`
- `padLoadVault()` L363 → `padMayLeave()`, `closePad()`
- `choiceDialog()` L373
- `filePicker()` L394
- `go()` L407

### `app/static/notes-numbers.js`

- `nnName()` L16
- `nnNumber()` L17
- `nnLook()` L21 → `nnBase()`
- `nnBase()` L41 → `nnName()`, `nnNumber()`
- `nnShow()` L87 → `nnLook()`, `nnNumber()`

### `app/static/notifications.js`

- `noteApp()` L32
- `noteIcon()` L33 → `noteApp()`
- `osNotesOn()` L37
- `setOsNotes()` L40
- `noteBanners()` L48 → `osNotesOn()`, `noteApp()`, `openTarget()`, `noteIcon()`
- `ago()` L76
- `notesOpen()` L85
- `loadNotes()` L87 → `notesOpen()`, `renderNotes()`, `noteBanners()`
- `startNotes()` L108 → `stopNotes()`, `loadNotes()`, `osNotesOn()`
- `stopNotes()` L114 → `closeNotes()`
- `openTarget()` L121
- `renderNotes()` L129 → `noteApp()`, `noteIcon()`, `ago()`, `closeNotes()`, `openTarget()`
- `openNotes()` L149 → `renderNotes()`, `loadNotes()`
- `closeNotes()` L161 → `notesOpen()`

### `app/static/phone.js`

- `applyPhone()` L15
- `tickPhoneClock()` L26
- `scrollParent()` L36
- `sheetSwipeable()` L46
- `sheetTouchStart()` L55 → `scrollParent()`
- `sheetTouchMove()` L67
- `sheetTouchEnd()` L87 → `settleSheet()`
- `settleSheet()` L106
- `homeTouchStart()` L114
- `homeTouchMove()` L120

### `app/static/places-map.js`

- `wrMap()` L10
- `fit()` L29
- `draw()` L40 → `fit()`
- `zoom()` L70 → `draw()`

### `app/static/places.js`

- `openPlaces()` L17 → `wrBuild()`, `wrLoad()`
- `closePlaces()` L25
- `togglePlaces()` L26
- `wrBuild()` L28
- `wrAsk()` L38
- `wrFar()` L39
- `wrDate()` L40
- `wrTimes()` L41
- `wrButton()` L42
- `wrChange()` L43
- `wrLoad()` L49 → `wrEmpty()`, `wrAsk()`, `wrDraw()`
- `wrEmpty()` L62 → `wrButton()`
- `wrHead()` L70
- `wrDraw()` L79 → `wrHead()`
- `wrDot()` L86 → `wrGo()`
- `wrGo()` L87 → `wrDraw()`
- `wrDay()` L89 → `wrFar()`, `wrDate()`, `wrGo()`, `wrHead()`, `wrButton()`, `wrDot()`, `wrAsk()`
- `wrPlaces()` L117 → `wrDate()`, `wrGo()`, `wrTimes()`, `wrHead()`, `wrDot()`
- `wrPlace()` L131 → `wrDraw()`, `wrAsk()`, `wrChange()`, `wrButton()`, `wrMerge()`, `wrDate()`, `wrTimes()`, `wrHead()`, `wrDot()`, `wrBars()`
- `wrBars()` L166
- `wrMerge()` L172 → `wrChange()`, `wrFar()`, `wrTimes()`

### `app/static/plan.js`

- `plSend()` L14 → `plTodo()`
- `plMark()` L28
- `plDone()` L47
- `plCheck()` L54 → `plDone()`, `plMark()`, `plTodo()`
- `plTodoBox()` L67 → `plTodoDraw()`
- `plTodo()` L73 → `plTodoDraw()`
- `plTodoDraw()` L80 → `plDialog()`, `plDrag()`
- `plDrag()` L99 → `plSend()`
- `plFree()` L139
- `plEvents()` L156
- `plDialog()` L164 → `plEvents()`, `plFree()`, `plSend()`
- `plToday()` L193 → `plEvents()`, `plFree()`

### `app/static/podcasts.js`

- `pcKey()` L46
- `pcTime()` L49
- `pcLong()` L58
- `pcState()` L79 → `pcKey()`, `pcLong()`, `pcTime()`
- `pcGet()` L89
- `pcPost()` L96
- `openPodcasts()` L106 → `pcBuild()`, `pcLoad()`
- `pcBuild()` L127 → `pcShow()`, `pcBar()`, `pcMiniView()`, `pcNav()`, `pcRenderSide()`, `pcMessage()`, `pcBarUpdate()`
- `pcSavePrefs()` L173
- `pcLoad()` L179 → `pcGet()`, `pcMessage()`, `pcRenderSide()`, `pcRender()`
- `pcRenderSide()` L210 → `pcShow()`
- `pcShow()` L241 → `pcRender()`
- `pcNav()` L249 → `pcRenderSide()`, `pcRender()`
- `pcRender()` L261 → `pcItemPage()`, `pcFindPage()`, `pcDiscoverPage()`, `pcConnectPage()`, `pcNowPage()`
- `pcHead()` L280
- `pcArt()` L286
- `pcBarLine()` L304
- `pcTile()` L311 → `pcState()`, `pcLong()`, `pcArt()`, `pcBarLine()`, `pcShow()`, `pcItemMenu()`
- `pcItemMenu()` L325 → `pcShow()`, `pcState()`, `pcPlay()`, `pcMarkPlayed()`
- `pcShelf()` L335
- `pcContinueCard()` L375 → `pcEpisodeTitle()`, `pcArt()`, `pcLong()`, `pcTime()`, `pcBarLine()`, `pcDetail()`, `pcPlay()`, `pcShow()`, `pcMarkPlayed()`, `pcHide()`
- `pcNowPage()` L399 → `pcHead()`, `pcNothingYet()`, `pcContinueList()`, `pcRecent()`, `pcShelf()`, `pcEpisodeRow()`
- `pcLibraryPage()` L435 → `pcRender()`, `pcSavePrefs()`, `pcHead()`, `pcLong()`, `pcShow()`, `pcSorted()`
- `pcFindPage()` L458 → `pcHead()`, `pcShelf()`, `pcEpisodeRow()`
- `pcDetail()` L472 → `pcGet()`
- `pcItemPage()` L479 → `pcNav()`, `pcShow()`, `pcItemDraw()`, `pcDetail()`
- `pcItemDraw()` L493 → `pcState()`, `pcToggle()`, `pcPlay()`, `pcKey()`, `pcMarkPlayed()`, `pcPost()`, `pcRefreshItem()`, `pcFeedDialog()`, `pcLong()`, `pcArt()`, +5
- `pcChapterRow()` L556 → `pcTime()`, `pcPlay()`, `pcSeek()`
- `pcEpisodeRow()` L566 → `pcState()`, `pcPlay()`, `pcToggle()`, `pcMarkPlayed()`, `pcShow()`, `pcKey()`, `pcArt()`, `pcDate()`, `pcBarLine()`
- `pcRefreshItem()` L593 → `pcLoad()`, `pcRender()`
- `pcFeedDialog()` L599 → `pcGet()`, `pcDate()`, `pcLong()`, `pcPost()`, `pcRefreshItem()`
- `pcDiscoverPage()` L635 → `pcHead()`, `pcShow()`, `pcGet()`
- `pcResult()` L663 → `pcShow()`, `pcPost()`, `pcLoad()`
- `pcConnectPage()` L687 → `pcHead()`, `pcLoad()`, `pcPost()`, `pcShow()`
- `pcNow()` L746 → `pcChapter()`
- `pcPlay()` L753 → `pcSync()`, `pcSeek()`, `pcPost()`, `pcBarUpdate()`, `pcRenderPanel()`, `pcMedia()`, `pcMarkRows()`
- `pcPos()` L791
- `pcSeek()` L800 → `pcTrackAt()`, `pcChapter()`, `pcBarTime()`
- `pcToggle()` L848 → `pcPos()`, `pcSeek()`
- `pcSkip()` L858 → `pcPos()`, `pcSeek()`
- `pcRate()` L860 → `pcSavePrefs()`, `pcBarUpdate()`, `pcPosition()`
- `pcChapter()` L869 → `pcPos()`
- `pcSync()` L880 → `pcPos()`, `pcKey()`, `pcPost()`
- `pcSleepOff()` L942 → `pcBarUpdate()`
- `pcSleepSet()` L949 → `pcSleepOff()`, `pcChapter()`
- `pcSleepMenu()` L978 → `pcSleepSet()`, `pcSleepOff()`
- `pcRateMenu()` L985 → `pcRate()`
- `pcBar()` L997 → `pcTime()`, `pcSeek()`, `pcSavePrefs()`, `pcIcon()`, `pcToggle()`, `pcRateMenu()`, `pcSleepMenu()`, `pcShow()`, `pcSkip()`, `pcPanel()`, +2
- `pcMiniView()` L1034 → `pcTime()`, `pcSeek()`, `pcMini()`, `pcRateMenu()`, `pcSleepMenu()`, `pcSavePrefs()`, `pcSkip()`, `pcToggle()`, `pcBarUpdate()`
- `pcMini()` L1079 → `pcMiniUpdate()`
- `pcMiniUpdate()` L1086 → `pcArt()`, `pcMiniTime()`
- `pcMiniTime()` L1121 → `pcPos()`, `pcNow()`, `pcTime()`
- `pcBarUpdate()` L1136 → `pcMiniUpdate()`, `pcArt()`, `pcBarTime()`
- `pcBarTime()` L1164 → `pcPos()`, `pcNow()`, `pcTime()`, `pcChapter()`, `pcMarkChapter()`, `pcMedia()`, `pcMiniTime()`
- `pcMarkRows()` L1187 → `pcKey()`, `pcMarkChapter()`
- `pcRenderPanel()` L1210 → `pcIcon()`, `pcTime()`, `pcSeek()`, `pcMarkChapter()`
- `pcMarkChapter()` L1233 → `pcChapter()`
- `pcMarkPlayed()` L1250 → `pcPost()`, `pcKey()`, `pcRender()`
- `pcHide()` L1259 → `pcKey()`, `pcPost()`, `pcRender()`
- `pcMedia()` L1273 → `pcNow()`, `pcAction()`, `pcSkip()`, `pcSeek()`, `pcPosition()`
- … and 18 less-connected functions

### `app/static/ready.js`

- `rdDay()` L8
- `rdButton()` L10 → `rdOpen()`
- `rdOpen()` L17 → `rdDay()`, `rdMemo()`
- `rdMemo()` L37

### `app/static/settings.js`

- `alertsRow()` L60 → `alertsMail()`
- `alertsMail()` L84
- `connectionState()` L154
- `connectionRow()` L167 → `closeSettings()`, `connectionState()`
- `icon()` L197
- `bytes()` L203
- `duration()` L215
- `lookup()` L225
- `loadCatalog()` L230
- `openSettings()` L240 → `loadCatalog()`, `loadSettings()`, `settingsFilter()`, `renderFilters()`, `renderRows()`, `refreshLive()`
- `closeSettings()` L261
- `markDockOpen()` L269 → `dockOpened()`
- `dockOpened()` L279
- `loadSettings()` L287 → `closeSettings()`, `renderSide()`
- `refreshLive()` L306 → `loadSettings()`
- `previewDesktop()` L317
- `previewTv()` L337 → `icon()`
- `previewCar()` L344 → `icon()`
- `renderSide()` L351 → `icon()`, `previewDesktop()`, `previewTv()`, `previewCar()`, `duration()`
- `forMode()` L422
- `categoryLabel()` L430
- `renderFilters()` L434 → `categoryLabel()`, `settingsFilter()`, `renderRows()`
- `settingsFilter()` L449
- `matches()` L464 → `forMode()`
- `renderRows()` L472 → `matches()`, `categoryLabel()`, `updateApplyBar()`
- `buildRow()` L487 → `renderSide()`, `wallpaperPicker()`, `configInput()`, `adminSwitch()`, `alertsRow()`, `connectionRow()`, `maintSetupRow()`, `maintTaskRow()`, `runAction()`, `lookup()`, +1
- `wallpaperPicker()` L647 → `renderSide()`
- `configInput()` L670 → `updateApplyBar()`
- `configRows()` L697
- `updateApplyBar()` L701 → `configRows()`
- `discardPending()` L707 → `renderRows()`
- `applyPending()` L712 → `configRows()`, `confirmDialog()`, `startAction()`, `renderRows()`
- `maintLoad()` L754
- `maintWhen()` L765
- `maintSetupRow()` L769 → `maintLoad()`
- `maintTaskRow()` L794 → `maintScheduleDialog()`, `maintLogs()`, `maintRun()`, `maintLoad()`, `maintWhen()`, `maintScheduleText()`, `maintWhenThere()`
- `ordinal()` L833
- `maintScheduleText()` L837 → `ordinal()`
- `maintWhenThere()` L844
- `maintScheduleDialog()` L853 → `ordinal()`, `confirmDialog()`, `maintScheduleText()`, `renderRows()`, `openModal()`
- `maintRun()` L921 → `confirmDialog()`, `maintLoad()`, `renderRows()`, `startAction()`
- `maintLogs()` L933 → `maintLoad()`, `openModal()`
- `runAction()` L957 → `confirmDialog()`, `startAction()`
- `startAction()` L967 → `jobDialog()`
- `adminSwitch()` L985 → `adminDialog()`, `setAdmin()`
- `setAdmin()` L992 → `showAdmin()`, `armAdmin()`
- `showAdmin()` L1009 → `renderRows()`, `renderSide()`
- `armAdmin()` L1029 → `noteAdmin()`
- `noteAdmin()` L1033 → `showAdmin()`
- `adminDialog()` L1041 → `setAdmin()`, `openModal()`
- `openModal()` L1072 → `closeModal()`
- `closeModal()` L1082
- `confirmDialog()` L1093 → `closeModal()`, `openModal()`
- `passwordDialog()` L1108 → `openModal()`
- `jobDialog()` L1149 → `waitForRestart()`, `loadSettings()`, `openModal()`
- `waitForRestart()` L1204
- `settingsSearchResults()` L1223 → `forMode()`

### `app/static/standby.js`

- `sbOn()` L64
- `sbPrefs()` L66
- `sbSave()` L71
- `setStandby()` L73 → `sbOn()`, `sbStart()`, `sbStop()`
- `sbBuild()` L98 → `sbPrefs()`, `setStandby()`, `sbSave()`, `sbNight()`, `sbChrome()`, `sbFaceBuild()`, `sbPhotosBuild()`, `sbScrolled()`, `sbPalette()`, `sbPaletteClose()`, +1
- `sbStart()` L150 → `sbPrefs()`, `sbDots()`, `sbWidgets()`, `sbChrome()`, `sbWake()`, `sbPhotosNext()`
- `sbStop()` L175
- `sbWake()` L184 → `sbOn()`
- `sbScrolled()` L191 → `sbSave()`, `sbDots()`, `sbPhotosNext()`, `sbTick()`
- `sbDots()` L209
- `sbChrome()` L214
- `sbNight()` L223
- `sbTick()` L231 → `sbOn()`, `sbFaceTick()`, `sbNight()`, `sbWidgets()`
- `sbColor()` L245
- `sbApplyColor()` L250 → `sbColor()`
- `sbTime()` L259
- `sbDate()` L264
- `sbAlarm()` L265
- `sbFaceBuild()` L270 → `sbApplyColor()`
- `sbFaceTick()` L308 → `sbTime()`, `sbDate()`, `sbAlarm()`, `sbWorld()`
- `sbWorld()` L364
- `sbPalette()` L404 → `sbSave()`, `sbApplyColor()`
- `sbPaletteClose()` L426
- `sbWidgets()` L430 → `sbOn()`, `sbWidget()`
- `sbWidget()` L437 → `sbDate()`, `sbTime()`
- `sbPhotosBuild()` L508 → `sbPhotosNext()`
- `sbPhotosNext()` L532 → `sbOn()`
- `sbPhotoInfo()` L570 → `setStandby()`

### `app/static/store.js`

- `normImage()` L26
- `checkUpdates()` L33 → `renderApps()`
- `hasUpdate()` L41 → `normImage()`
- `isOpen()` L68
- `toggleStore()` L73
- `openStore()` L75 → `renderStore()`, `checkApps()`, `checkUpdates()`
- `closeStore()` L87 → `isOpen()`
- `waitForJob()` L97
- `postAction()` L120
- `actionDone()` L134 → `postAction()`, `waitForJob()`
- `checkApps()` L142 → `postAction()`, `renderApps()`, `waitForJob()`
- `appAction()` L171 → `postAction()`, `renderStore()`, `waitForJob()`, `normImage()`, `renderApps()`, `checkApps()`
- `renderApps()` L246 → `renderStore()`
- `storeMatches()` L250
- `renderStore()` L255 → `renderImport()`
- `button()` L306
- `siteCard()` L314 → `siteOpenIn()`, `addressDialog()`, `appAction()`, `button()`
- `siteOpenIn()` L329
- `addressDialog()` L340 → `actionDone()`, `renderStore()`
- `siteDialog()` L380 → `postAction()`, `waitForJob()`, `renderStore()`
- `storeCard()` L435 → `renderStore()`, `siteCard()`, `hasUpdate()`, `button()`, `appAction()`, `logsDialog()`, `addressDialog()`
- `logsDialog()` L502 → `postAction()`, `waitForJob()`
- `availableCard()` L533 → `button()`, `appAction()`
- `startImport()` L575 → `renderStore()`
- `leaveImport()` L582 → `renderStore()`
- `titleCase()` L587
- `freeServices()` L591
- `webPort()` L595
- `appDefaults()` L600 → `webPort()`, `titleCase()`
- `guessOwner()` L612
- `reassignOwners()` L627 → `freeServices()`, `guessOwner()`
- `defaultAnswer()` L637 → `freeServices()`, `appDefaults()`, `reassignOwners()`
- `scanFolder()` L646 → `renderStore()`, `postAction()`, `waitForJob()`
- `renderImport()` L677
- `importHead()` L682
- `actionsRow()` L686
- `importPathStep()` L690 → `scanFolder()`, `importHead()`, `actionsRow()`, `button()`
- `importPickStep()` L705 → `renderStore()`, `button()`, `defaultAnswer()`, `importHead()`, `actionsRow()`
- `plannedApps()` L736 → `freeServices()`
- `importFileStep()` L746 → `appDefaults()`, `reassignOwners()`, `renderStore()`, `plannedApps()`, `button()`, `runImports()`, `actionsRow()`
- `plannedAll()` L853 → `plannedApps()`
- `runImports()` L857 → `plannedAll()`, `renderStore()`, `webPort()`, `postAction()`, `waitForJob()`, `checkApps()`
- `importRunStep()` L890 → `plannedAll()`, `importHead()`, `actionsRow()`, `button()`

### `app/static/tasks.js`

- `tkGet()` L35
- `tkSend()` L42
- `tkProject()` L50
- `tkLabel()` L51
- `tkColor()` L52
- `tkMode()` L53
- `tkYmd()` L54
- `tkZone()` L55
- `tkDue()` L58
- `openTasks()` L73 → `tkBuild()`, `tkCheck()`
- `toggleTasks()` L80 → `openTasks()`
- `tkGoTo()` L83 → `openTasks()`, `tkProject()`, `tkShow()`, `tkOpen()`
- `closeTasks()` L89
- `tkBuild()` L91 → `tkShow()`
- `tkCheck()` L122 → `tkGet()`, `tkLoadMeta()`, `tkProject()`, `tkShow()`
- `tkLoadMeta()` L133 → `tkGet()`, `tkRenderSide()`
- `tkSave()` L140
- `tkRenderNote()` L143
- `tkRenderSide()` L162 → `tkKeepFocus()`
- `tkRenderSideNow()` L164 → `tkColor()`, `tkShow()`, `tkProject()`, `tkProjectMenu()`, `tkDropOnProject()`
- `tkShow()` L197 → `tkSave()`, `tkRenderSide()`, `tkMode()`, `tkGet()`, `tkYmd()`, `tkZone()`, `tkRender()`
- `tkRender()` L235 → `tkKeepFocus()`
- `tkRenderNow()` L237 → `tkProject()`, `tkMode()`, `tkSetMode()`, `tkProjectMenu()`, `tkBoard()`, `tkList()`, `tkMarkSelected()`
- `tkSetMode()` L260 → `tkSave()`, `tkShow()`
- `tkList()` L269 → `tkAddRow()`, `tkYmd()`, `tkDue()`, `tkRow()`, `tkReorder()`, `tkShow()`
- `tkAddRow()` L315 → `tkSend()`, `tkShow()`
- `tkRow()` L334 → `tkToggleDone()`, `tkDue()`, `tkProject()`, `tkLabel()`, `tkLabelChip()`, `tkColor()`, `tkOpen()`, `tkTaskMenu()`
- `tkLabelChip()` L356 → `tkColor()`
- `tkToggleDone()` L364 → `tkSend()`, `tkShow()`, `tkDue()`
- `tkReorder()` L378 → `tkSend()`
- `tkBoard()` L411 → `tkRenameBucket()`, `tkBucketMenu()`, `tkCard()`, `tkAddRow()`, `tkDropColumn()`, `tkNewBucket()`
- `tkCard()` L430 → `tkDue()`, `tkLabel()`, `tkLabelChip()`, `tkColor()`, `tkOpen()`, `tkTaskMenu()`, `tkRender()`, `tkBoardCounts()`
- `tkBoardCounts()` L455
- `tkDropColumn()` L464 → `tkBoardCounts()`, `tkSend()`, `tkShow()`
- `tkDropOnProject()` L499 → `tkSend()`, `tkProject()`, `tkShow()`
- `tkTaskMenu()` L514 → `tkOpen()`, `tkToggleDone()`, `tkEndOf()`, `tkPatch()`, `tkDelete()`
- `tkEndOf()` L526
- `tkPatch()` L528 → `tkSend()`, `tkOpen()`, `tkShow()`
- `tkDelete()` L534 → `tkFocus()`, `tkClose()`, `tkSend()`, `tkShow()`
- `tkProjectMenu()` L543 → `tkSetMode()`, `tkShow()`, `tkRenameProject()`, `tkDeleteProject()`
- `tkBucketMenu()` L553 → `tkRenameBucket()`, `tkFocus()`, `tkSend()`, `tkShow()`
- `tkAsk()` L564 → `tkFocus()`
- `tkNewProject()` L570 → `tkAsk()`, `tkSend()`, `tkLoadMeta()`, `tkShow()`
- `tkRenameProject()` L579 → `tkAsk()`, `tkLoadMeta()`, `tkRender()`, `tkSend()`
- `tkDeleteProject()` L584 → `tkFocus()`, `tkSend()`, `tkLoadMeta()`, `tkShow()`
- `tkNewBucket()` L592 → `tkAsk()`, `tkSend()`, `tkShow()`
- `tkRenameBucket()` L597 → `tkAsk()`, `tkSend()`, `tkShow()`
- `tkClose()` L604 → `tkMarkSelected()`, `tkFocus()`
- `tkMarkSelected()` L612
- `tkOpen()` L618 → `tkSend()`, `tkShow()`, `tkToggleDone()`, `tkYmd()`, `tkKeepFocus()`, `tkColor()`, `tkAsk()`, `tkDelete()`, `tkMarkSelected()`
- `tkKeepFocus()` L734
- `tkFocus()` L740
- `tkKeys()` L745 → `tkClose()`, `tkToggleDone()`, `tkOpen()`, `tkDelete()`, `tkSetMode()`

### `app/static/terminal.js`

- `inRanges()` L34
- `cellWidth()` L45 → `inRanges()`
- `color256()` L53
- `TermScreen` L66
- `.constructor()` L67 → `.reset()`
- `.answer()` L79
- `.reset()` L81 → `.scheduleDraw()`, `.blankLine()`
- `.blankLine()` L105
- `.resize()` L109 → `.pushBack()`, `.scheduleDraw()`
- `.write()` L156 → `.feed()`, `.scheduleDraw()`
- `.feed()` L161 → `.escape()`, `.csiChar()`, `.endOsc()`, `.control()`, `.put()`
- `.control()` L186 → `.lineFeed()`
- `.put()` L197 → `cellWidth()`, `.lineFeed()`
- `.lineFeed()` L232 → `.scrollUp()`
- `.pushBack()` L237 → `.fillRow()`
- `.scrollUp()` L245 → `.pushBack()`, `.bgAttr()`, `.blankLine()`
- `.scrollDown()` L254 → `.bgAttr()`, `.blankLine()`
- `.bgAttr()` L262
- `.escape()` L264 → `.lineFeed()`, `.scrollDown()`, `.reset()`
- `.endOsc()` L284
- `.csiChar()` L297 → `.csi()`
- `.csi()` L307 → `.eraseDisplay()`, `.eraseLine()`, `.blank()`, `.bgAttr()`, `.scrollDown()`, `.scrollUp()`, `.sgr()`, `.mode()`, `.answer()`
- `.mode()` L385 → `.altScreen()`
- `.altScreen()` L397 → `.blankLine()`
- `.sgr()` L413 → `color256()`
- `.blank()` L444 → `.bgAttr()`
- `.eraseLine()` L450 → `.blank()`
- `.eraseDisplay()` L456 → `.eraseLine()`, `.blank()`
- `.scheduleDraw()` L471 → `.draw()`
- `.fillRow()` L478
- `.draw()` L516 → `.fillRow()`
- `keySequence()` L536
- `makeTerm()` L567 → `wireTerminal()`
- `mainTerm()` L577
- `openTerminal()` L584 → `mainTerm()`, `showTerminalWindow()`, `terminalReady()`, `startTerminal()`, `newTerminal()`
- `openTerminalAt()` L603 → `newTerminalWindow()`, `terminalReady()`, `mainTerm()`, `showTerminalWindow()`, `sendTerminal()`, `newTerminal()`
- `newTerminalWindow()` L618 → `openTerminal()`, `terminalReady()`, `makeTerm()`, `closeTerminal()`, `hideTerminal()`, `newTerminal()`
- `termFont()` L644
- `terminalReady()` L653 → `termFont()`, `terminalOffDialog()`
- `newTerminal()` L675 → `showTerminalWindow()`, `termFont()`, `measureTerminal()`, `startTerminal()`
- `measureTerminal()` L694
- `showTerminalWindow()` L710
- `startTerminal()` L712 → `showTerminalWindow()`, `measureTerminal()`, `TermScreen`, `sendTerminal()`, `connectTerminal()`
- `connectTerminal()` L729 → `measureTerminal()`, `endTerminal()`, `reconnectTerminal()`
- `reconnectTerminal()` L782 → `endTerminal()`
- `endTerminal()` L796
- `sendTerminal()` L808
- `resizeTerminal()` L814 → `measureTerminal()`
- `closeTerminal()` L826 → `hideTerminal()`
- `hideTerminal()` L845
- `termKeysBar()` L863 → `termModsShow()`, `sendTerminal()`, `termKeyWithMods()`, `termModsUsed()`
- `termModsShow()` L904
- `termKeyWithMods()` L913 → `keySequence()`
- `termModsUsed()` L918 → `termModsShow()`
- `termCell()` L925
- `termMouseReport()` L930
- `termMouse()` L935 → `termCell()`, `sendTerminal()`, `termMouseReport()`
- `termPaste()` L957 → `sendTerminal()`
- `termPastePictures()` L961 → `sendTerminal()`, `termPaste()`
- `wireTerminal()` L971 → `keySequence()`, `termModsUsed()`, `termPastePictures()`, `termPaste()`, `termMouse()`, `termCell()`, `termMouseReport()`, `resizeTerminal()`, `termKeysBar()`, `closeTerminal()`, +2
- … and 4 less-connected functions

### `app/static/tiling.js`

- `tilingOn()` L20
- `windowLayout()` L23
- `setWindowLayout()` L24 → `windowLayout()`, `winLayout()`
- `tilesReset()` L32
- `wsOf()` L39
- `wsHere()` L40 → `wsOf()`
- `wsClaim()` L41
- `wsWindows()` L45 → `wsOf()`
- `switchWorkspace()` L49 → `wsWindows()`, `wsOf()`, `winLayout()`
- `moveToWorkspace()` L75 → `switchWorkspace()`
- `tileLeaves()` L85
- `tilePath()` L86
- `tileInsert()` L92 → `tileLeaves()`, `tilePath()`, `tileArea()`
- `tileRemove()` L107 → `tilePath()`
- `tileArea()` L117
- `tileLay()` L122
- `tiledHere()` L140 → `tilingOn()`, `wsOf()`
- `tileBox()` L147 → `tiledHere()`
- `winLayout()` L151 → `tileLeaves()`, `tileRemove()`, `tileInsert()`, `tileArea()`, `tileLay()`
- `tileDrop()` L167 → `tileLeaves()`, `tileSwap()`
- `tileSwap()` L175 → `tilePath()`
- `toggleFloating()` L185 → `tilingOn()`, `centerWindow()`, `winLayout()`
- `centerWindow()` L196 → `tileBox()`
- `resizeActive()` L209 → `tileBox()`, `tilePath()`, `winLayout()`
- `windowToward()` L238 → `wsHere()`
- `focusToward()` L256 → `windowToward()`, `wsHere()`
- `moveToward()` L264 → `tileBox()`, `windowToward()`, `tileSwap()`, `winLayout()`
- `powerMenu()` L286
- `closeActive()` L301
- `openOrNew()` L310

### `app/static/time.js`

- `ytFront()` L20
- `ytPlaying()` L30
- `ytTick()` L42 → `ytPlaying()`, `ytFront()`, `ytLimit()`, `ytTell()`
- `ytBeat()` L68
- `ytTell()` L81 → `ytBeat()`, `ytKnow()`
- `ytKnow()` L91
- `ytStart()` L103 → `ytKnow()`
- `ytDay()` L113
- `ytLimit()` L114 → `ytDay()`, `ytStop()`, `ytName()`
- `ytStop()` L127 → `ytDay()`, `ytLong()`, `ytName()`
- `openTime()` L142 → `ytBuild()`, `ytTell()`
- `toggleTime()` L147
- `closeTime()` L148
- `ytName()` L150
- `ytLong()` L151
- `ytIcon()` L152
- `ytBuild()` L154
- `ytDays()` L166
- `ytLoad()` L168 → `ytDays()`, `ytDay()`
- `ytSum()` L180
- `ytDraw()` L182 → `ytDay()`, `ytSum()`, `ytLoad()`, `ytLong()`, `ytButton()`, `ytBars()`, `ytIcon()`, `ytName()`, `ytLimitMenu()`, `ytWhere()`
- `ytWhere()` L217 → `ytLong()`
- `ytButton()` L225
- `ytBars()` L229
- `ytTip()` L240 → `ytButton()`, `ytLimitMenu()`, `ytName()`, `ytLong()`
- `ytLimitMenu()` L248 → `ytStart()`, `ytLong()`, `ytName()`
- `ytSwitch()` L261 → `ytLoad()`
- `ytForget()` L267 → `ytLoad()`

### `app/static/today.js`

- `openToday()` L16 → `tdBuild()`, `tdLoad()`
- `toggleToday()` L21 → `openToday()`
- `closeToday()` L22
- `tdBuild()` L24 → `tdLoad()`
- `tdZone()` L53
- `tdYmd()` L54
- `tdTime()` L55
- `tdDays()` L56
- `tdCount()` L57
- `tdGet()` L60
- `tdLine()` L69
- `tdSame()` L76
- `tdTimes()` L83 → `tdTime()`, `tdYmd()`
- `tdEvents()` L92 → `tdLine()`, `tdSame()`, `tdTimes()`
- `tdTile()` L98
- `tdSay()` L104
- `tdUntil()` L108
- `tdAgo()` L185 → `tdTime()`, `tdYmd()`
- `tdTask()` L192 → `tdYmd()`, `tdLine()`, `tdTime()`
- `tdVideos()` L206
- `tdPodcasts()` L210
- `tdBooks()` L218
- `tdHead()` L226
- `tdLoad()` L232 → `tdHead()`, `tdYmd()`, `tdSay()`, `tdShow()`
- `tdShow()` L252

### `app/static/tv.js`

- `tvOn()` L81
- `setTv()` L83 → `tvOn()`, `tvShow()`, `tvControlCenterClose()`
- `tvBuild()` L99 → `tvControlCenterClose()`, `tvOn()`, `tvTiles()`
- `tvShow()` L125 → `tvBuild()`, `tvTiles()`, `tvFeed()`
- `tvColumns()` L145
- `tvAppList()` L148
- `tvTiles()` L152 → `tvAppList()`, `tvColumns()`
- `tvIcon()` L168
- `tvTile()` L178 → `tvIcon()`, `tvFocusSoon()`, `tvFocused()`, `tvTiltReset()`, `tvTilt()`
- `tvFocused()` L196 → `tvScrollTo()`, `tvShelf()`
- `tvScrollTo()` L208
- `tvScrolled()` L215
- `tvTilt()` L220
- `tvTiltReset()` L229
- `tvNudge()` L232
- `tvFeedItems()` L245
- `tvFeed()` L257 → `tvFeedItems()`, `tvHoverFocus()`
- `tvHoverFocus()` L283
- `tvVideoList()` L289
- `tvBackdrop()` L311
- `tvHead()` L330
- `tvCard()` L335
- `tvShelf()` L343 → `tvBackdrop()`, `tvHead()`, `tvVideosShelf()`, `tvFeedShelf()`, `tvCard()`
- `tvFeedShelf()` L380 → `tvFeedItems()`, `tvBackdrop()`, `tvHoverFocus()`, `tvHead()`
- `tvVideosShelf()` L395 → `tvVideoList()`, `tvBackdrop()`, `tvHead()`, `tvCard()`, `tvFocusSoon()`
- `tvControlCenter()` L418 → `tvControlCenterClose()`, `tvFocusSoon()`
- `tvControlCenterClose()` L458
- `tvScope()` L473
- `tvShown()` L486
- `tvFocusFirst()` L494 → `tvScrollTo()`
- `tvFocusLost()` L510 → `tvScope()`, `tvShown()`
- `tvFocusSoon()` L523 → `tvOn()`, `tvScope()`, `tvFocusFirst()`, `tvFocusLost()`
- `tvMove()` L537 → `tvScope()`, `tvShown()`, `tvNudge()`
- `tvBack()` L563 → `tvControlCenterClose()`, `tvFocusSoon()`, `tvFocusFirst()`, `tvFocusLost()`, `tvScrollTo()`

### `app/static/usage.js`

- `toggleUsage()` L30
- `openUsage()` L32 → `buildUsage()`, `tickUsage()`, `measureApps()`
- `closeUsage()` L44
- `percent()` L54
- `push()` L56
- `tickUsage()` L63 → `push()`, `percent()`, `usageSource()`
- `measureApps()` L90 → `renderByApp()`
- `svgEl()` L117
- `lineChart()` L126 → `svgEl()`, `usageAgo()`
- `usageAgo()` L189
- `usageSource()` L195
- `usageMeter()` L211
- `usageTile()` L221
- `usageLevel()` L232
- `buildUsage()` L236 → `usageTile()`, `lineChart()`, `usageLevel()`, `usageMeter()`, `percent()`, `renderTabs()`
- `renderTabs()` L296 → `renderByApp()`
- `renderByApp()` L311

### `app/static/videos.js`

- `vdTime()` L31
- `vdOnline()` L36
- `vdGet()` L38
- `vdPost()` L45
- `openVideos()` L54 → `vdBuild()`, `vdLoad()`
- `toggleVideos()` L59 → `openVideos()`
- `closeVideos()` L60 → `vdStop()`
- `vdBuild()` L65 → `vdShow()`, `vdStop()`
- `vdLoad()` L91 → `vdGet()`, `vdOnline()`, `vdSide()`, `vdRender()`
- `vdSide()` L102 → `vdOnline()`
- `vdShow()` L120 → `vdSide()`, `vdRender()`
- `vdBack()` L128 → `vdRender()`, `vdSide()`
- `vdRender()` L130 → `vdConnectPage()`, `vdHomePage()`, `vdLocalHome()`, `vdOnline()`, `vdFolderPage()`, `vdSearchPage()`
- `vdArt()` L151
- `vdSub()` L165 → `vdTime()`
- `vdCard()` L171 → `vdArt()`, `vdSub()`, `vdPlay()`, `vdShow()`, `vdMenu()`
- `vdMenu()` L183 → `vdPlay()`, `vdMark()`, `vdShow()`
- `vdShelf()` L194 → `vdCard()`
- `vdHomePage()` L202 → `vdShelf()`
- `vdLocalHome()` L210 → `vdShelf()`
- `vdFolderPage()` L220 → `vdCard()`
- `vdLibraryPage()` L227 → `vdGet()`, `vdRender()`, `vdCard()`
- `vdSearchPage()` L239 → `vdOnline()`, `vdCard()`, `vdGet()`
- `vdItemPage()` L253 → `vdGet()`, `vdButton()`, `vdEpLabel()`, `vdPlay()`, `vdClock()`, `vdMark()`, `vdRender()`, `vdArt()`, `vdSub()`, `vdEpisodeRow()`, +1
- `vdClock()` L284
- `vdEpLabel()` L285
- `vdButton()` L287
- `vdEpisodeRow()` L293 → `vdArt()`, `vdClock()`, `vdTime()`, `vdPlay()`, `vdMenu()`
- `vdMark()` L303 → `vdPost()`
- `vdConnectPage()` L312 → `vdOnline()`, `vdPost()`, `vdLoad()`, `vdShow()`
- `vdPlay()` L356 → `vdStop()`, `vdEpLabel()`, `vdSave()`
- `vdSave()` L390 → `vdPost()`
- `vdStop()` L402 → `vdSave()`, `vdGet()`, `vdOnline()`, `vdRender()`

### `app/static/voicememos.js`

- `openVoiceMemos()` L31 → `vmBuild()`, `vmLoad()`
- `toggleVoiceMemos()` L36
- `closeVoiceMemos()` L37 → `vmStop()`
- `vmBuild()` L43 → `vmPlaying()`, `vmLength()`, `vmRecorder()`
- `vmSave()` L70
- `vmClock()` L71
- `vmPath()` L72
- `vmUrl()` L73 → `vmPath()`
- `vmKeyOf()` L74
- `vmTitle()` L75
- `vmPost()` L76
- `vmFailed()` L77
- `vmLoad()` L84 → `vmShut()`, `vmDraw()`
- `vmDraw()` L97 → `vmPlaying()`, `vmTime()`
- `vmRow()` L105 → `vmTitle()`, `vmClock()`, `vmKeyOf()`, `vmOpen()`, `vmShut()`, `vmMenu()`, `vmPlayer()`
- `vmMenu()` L115 → `vmDelete()`, `vmDownload()`, `vmRename()`, `vmUrl()`
- `vmDownload()` L118
- `vmRename()` L119 → `vmTitle()`, `vmPath()`, `vmPost()`, `vmFailed()`, `vmKeyOf()`, `vmSave()`, `vmShut()`, `vmLoad()`
- `vmDelete()` L130 → `vmShut()`, `vmPath()`, `vmPost()`, `vmFailed()`, `vmTitle()`, `vmLoad()`
- `vmOpen()` L140 → `vmUrl()`, `vmDraw()`, `vmWave()`
- `vmShut()` L150 → `vmDraw()`
- `vmAll()` L156 → `vmKeyOf()`
- `vmLength()` L157 → `vmKeyOf()`, `vmSave()`, `vmClock()`, `vmTime()`
- `vmGo()` L165 → `vmAll()`, `vmTime()`
- `vmPlayer()` L171 → `vmAll()`, `vmGo()`, `vmSave()`, `vmMenu()`
- `vmPlay()` L196
- `vmPlaying()` L200
- `vmTime()` L208 → `vmAll()`, `vmClock()`, `vmWaveDraw()`
- `vmPeaks()` L219
- `vmWave()` L225 → `vmUrl()`, `vmPeaks()`, `vmKeyOf()`, `vmLength()`, `vmWaveDraw()`
- `vmBars()` L238
- `vmWaveDraw()` L251 → `vmAll()`, `vmBars()`
- `vmRecorder()` L260
- `vmElapsed()` L284
- `vmName()` L285
- `vmStart()` L287 → `vmRecorder()`, `vmName()`, `vmDone()`, `vmClock()`, `vmElapsed()`, `vmBars()`
- `vmStop()` L330
- `vmDone()` L334 → `vmElapsed()`, `vmRecorder()`, `vmKeep()`
- `vmKeep()` L349 → `vmDraw()`, `vmPost()`, `vmFailed()`, `vmSave()`, `vmLoad()`
- `vmUnsavedRow()` L364 → `vmKeep()`, `vmDownload()`, `vmClock()`, `vmTitle()`

### `app/static/welcome-apps.js`

- `welcomeOpenButton()` L39
- `welcomeLinks()` L126
- `layeredState()` L151
- `welcomeChip()` L166 → `welcomeLinks()`, `layeredState()`
- `welcomeHow()` L177 → `welcomeMapKey()`, `welcomeOpenButton()`
- `welcomeMapKey()` L260

### `app/static/welcome.js`

- `welcomeOpen()` L15
- `openWelcome()` L18 → `goWelcome()`
- `closeWelcome()` L35 → `welcomeOpen()`, `spotlight()`
- `goWelcome()` L45 → `renderWelcome()`
- `welcomeTo()` L51 → `closeWelcome()`, `openWelcome()`
- `welcomeChapters()` L64 → `goWelcome()`
- `renderWelcome()` L76 → `welcomeChapters()`, `spotlight()`
- `spotlight()` L101
- `welcomeText()` L113
- `welcomeKnown()` L168
- `lookForApps()` L177 → `welcomeKnown()`, `goWelcome()`, `welcomeOpen()`
- `welcomeButton()` L287

### `app/static/widgets.js`

- `pct()` L21
- `value()` L57
- `statText()` L76
- `bar()` L83
- `arc()` L93
- `wDay()` L231
- `wTime()` L238
- `wYmd()` L239
- `wZone()` L240
- `wGet()` L241
- `appWidgetValue()` L302
- `update()` L372
- `widgetDef()` L394
- `openWidget()` L398
- `widgetNode()` L408 → `openWidget()`
- `drawWidgets()` L428 → `widgetNode()`
- `redrawWidgets()` L446 → `drawWidgets()`
- `homeWidgetsChosen()` L453 → `widgetDef()`
- `loadWidgetCatalog()` L458
- `refreshWidgets()` L465 → `loadWidgetCatalog()`, `redrawWidgets()`, `update()`
- `startWidgets()` L486 → `stopWidgets()`, `refreshWidgets()`
- `stopWidgets()` L495
- `saveWidgets()` L500 → `redrawWidgets()`
- `removeWidget()` L517 → `saveWidgets()`
- `editWidgets()` L524 → `loadWidgetCatalog()`, `refreshWidgets()`, `widgetNode()`, `saveWidgets()`

### `app/static/windows.js`

- `desktopMode()` L22
- `computerScreen()` L28
- `smallTouch()` L33
- `dockHides()` L38 → `winLoad()`
- `dockAway()` L39 → `desktopMode()`, `dockHides()`, `smallTouch()`
- `setDockHide()` L40 → `winSave()`, `desktopMode()`
- `sidewaysPhone()` L61 → `computerScreen()`, `smallTouch()`, `winLoad()`
- `landPhone()` L66 → `sidewaysPhone()`, `winLoad()`
- `setLandStyle()` L67 → `winSave()`, `landSync()`, `desktopMode()`, `winApply()`
- `landOn()` L75 → `desktopMode()`
- `wantDesktop()` L77 → `computerScreen()`, `sidewaysPhone()`, `winLoad()`
- `landSync()` L79 → `landPhone()`, `desktopMode()`, `smallTouch()`, `switchDesktopMode()`, `wantDesktop()`, `landOn()`
- `winLoad()` L93
- `winSave()` L101
- `sideToggle()` L111 → `winSave()`, `winLoad()`
- `appsInTabs()` L145 → `winLoad()`
- `firefoxApp()` L153
- `openInFor()` L154 → `winLoad()`, `firefoxApp()`
- `setOpenIn()` L180 → `winLoad()`, `winSave()`
- `openInItems()` L186 → `openInFor()`, `setOpenIn()`, `firefoxApp()`
- `setDesktopMode()` L231 → `computerScreen()`, `sidewaysPhone()`, `winSave()`, `desktopMode()`, `landSync()`, `switchDesktopMode()`
- `currentMode()` L250 → `desktopMode()`
- `setMode()` L272 → `modeName()`, `currentMode()`, `setModeNow()`, `modeDip()`
- `modeItems()` L287 → `computerScreen()`, `currentMode()`, `setMode()`
- `switchDesktopMode()` L323 → `winTurnKeeps()`, `winPark()`, `winGenieStop()`, `winPlace()`, `raiseWindow()`
- `registerWindow()` L383 → `winFrame()`, `winZoomApply()`
- `winFrame()` L391 → `minimizeWindow()`, `toggleMaximize()`, `winZoom()`, `winPointerDown()`, `winMenu()`
- `zoomFromIcon()` L469 → `homeIcon()`, `sheetToRect()`
- `zoomToIcon()` L480 → `homeIcon()`, `sheetToRect()`
- `openWindow()` L493 → `desktopMode()`, `zoomFromIcon()`, `winPlace()`, `raiseWindow()`, `winDock()`, `winGenie()`
- `closeWindow()` L530 → `winGenieIcon()`, `desktopMode()`, `zoomToIcon()`, `winOnTop()`, `winGenie()`, `winActivateTop()`, `winFocusNext()`, `winDock()`, `winGenieStop()`
- `toggleWindow()` L571 → `desktopMode()`, `raiseWindow()`, `minimizeWindow()`
- `raiseWindow()` L579 → `desktopMode()`, `winGenie()`, `winDock()`
- `winActivateTop()` L602 → `raiseWindow()`
- `minimizeWindow()` L622 → `desktopMode()`, `winOnTop()`, `winGenie()`, `winActivateTop()`, `winFocusNext()`, `winDock()`
- `winGenieStop()` L656
- `winGenie()` L662 → `winGenieStop()`
- `winTop()` L711 → `desktopMode()`, `landOn()`
- `winLeft()` L713 → `landOn()`
- `winArea()` L714 → `landOn()`, `landRight()`, `winLeft()`, `dockAway()`, `winTop()`
- `winPlace()` L721 → `winArea()`, `winApply()`
- `winApply()` L737 → `winArea()`, `landOn()`, `winLeft()`, `winTop()`
- `winRemember()` L770 → `winSave()`
- `winSnap()` L776 → `winApply()`, `winRemember()`
- `toggleMaximize()` L784 → `desktopMode()`, `landOn()`, `winSnap()`
- `winPointerDown()` L790 → `desktopMode()`, `landOn()`, `winDragStart()`
- `winDragStart()` L795 → `raiseWindow()`, `winTop()`
- `winPointerMove()` L805 → `winTop()`, `winSnapHint()`, `winApply()`
- `winPointerUp()` L853 → `winSnapHint()`, `winTop()`, `winApply()`, `winRemember()`
- `winSnapHint()` L870 → `winArea()`, `winTop()`
- `winKeys()` L884 → `raiseWindow()`, `winTop()`
- `winMenu()` L905 → `reloadAppWindow()`, `winZoomable()`, `winZoom()`, `winZoomOf()`, `toggleMaximize()`, `winSnap()`, `winKeys()`, `minimizeWindow()`
- `winZoomable()` L941
- `winZoomOf()` L942 → `winLoad()`, `winZoomKind()`
- `winZoomApply()` L944 → `winZoomable()`, `winZoomOf()`
- `winZoom()` L957 → `winZoomable()`, `winZoomOf()`, `winLoad()`, `winZoomKind()`, `winSave()`, `winZoomApply()`
- `winDock()` L1033 → `desktopMode()`, `winDockItem()`, `dockRunMotion()`
- `winDockItem()` L1105 → `openWindow()`, `toggleWindow()`
- `openAppWindow()` L1132 → `toggleWindow()`, `frameCheck()`, `openInFirefox()`, `raiseWindow()`, `closeWindow()`, `headButton()`, `reloadAppWindow()`, `registerWindow()`, `openWindow()`
- `openInFirefox()` L1188 → `appsInTabs()`, `desktopMode()`
- … and 37 less-connected functions

### `app/static/year-months.js`

- `yrNumbers()` L9
- `yrEra()` L10
- `yrMost()` L12
- `yrDone()` L18 → `yrEra()`, `yrNumbers()`
- `yrOn()` L19 → `yrEra()`, `yrNumbers()`
- `yrMarks()` L22 → `yrDone()`, `yrMost()`, `yrOn()`, `yrEra()`, `yrNumbers()`
- `yrHighlights()` L41 → `yrTo()`, `yrMarks()`
- `yrRow()` L69
- `yrHighlightCards()` L74 → `yrHighlights()`
- `yrChapters()` L87
- `yrChapterCard()` L104 → `yrRow()`
- `yrEntry()` L115
- `yrJournalCards()` L120 → `yrEntry()`
- `yrWith()` L130 → `yrEra()`
- `yrTo()` L131
- `yrMonthsCard()` L133 → `yrMarks()`, `yrWith()`, `yrEra()`, `yrTo()`
- `yrMonthCard()` L142 → `yrEra()`, `yrMarks()`, `yrDone()`, `yrEntry()`, `yrRow()`, `yrTo()`
- `yrBaseCard()` L156 → `yrRow()`

### `app/static/year-music.js`

- `yrCover()` L7
- `yrPlay()` L8
- `yrSong()` L12 → `yrCover()`, `yrPlay()`
- `yrShare()` L13
- `yrBars()` L15
- `yrHourly()` L17
- `yrMusicCards()` L41

### `app/static/year.js`

- `yrNumber()` L18
- `yrMany()` L19 → `yrNumber()`
- `yrDate()` L20
- `yrMonth()` L21
- `openYear()` L23 → `yrGo()`, `yrLoad()`
- `yrLoad()` L47 → `yrTone()`, `yrFirst()`, `yrDraw()`
- `yrTone()` L73
- `yrGo()` L74
- `yrDraw()` L81 → `yrGo()`, `yrTone()`
- `yrButton()` L99
- `yrSay()` L100
- `yrBig()` L101
- `yrTop()` L102
- `yrMonths()` L105 → `yrMonth()`, `yrNumber()`
- `yrFirst()` L111 → `openYear()`, `yrButton()`, `yrBig()`, `yrSay()`
- `yrHours()` L120
- `yrPhoto()` L125 → `yrDate()`
- `yrPlaylist()` L154
- `yrSums()` L166 → `yrNumber()`
- `yrLast()` L171 → `yrSums()`, `yrBig()`, `yrButton()`, `yrPicture()`, `yrSay()`
- `yrPicture()` L176

### `app/web/handler.py`

- `Request` L35
- `.do_GET()` L44 → `.dispatch()`
- `.do_HEAD()` L47 → `.dispatch()`
- `.do_POST()` L50 → `.dispatch()`
- `.do_PUT()` L53 → `.dispatch()`
- `.dispatch()` L56 → `find()`, `.cross_site()`, `.send_json()`, `.logged_in()`, `.send()`, `.read_json()`, `.admin()`, `places_on()`
- `.arg()` L79
- `._from_proxy()` L88
- `._visitor()` L95 → `._from_proxy()`
- `.client()` L115 → `._visitor()`
- `.https()` L118 → `._from_proxy()`
- `.allowed()` L121 → `._visitor()`
- `.parse_request()` L132 → `.allowed()`, `.client()`, `._from_proxy()`, `note_refused()`
- `.cross_site()` L145
- `.session_token()` L154
- `.logged_in()` L162 → `session_id()`, `.session_token()`
- `.admin()` L169 → `admin_on()`
- `.cookie_header()` L173 → `.https()`
- `.read_json()` L184
- `.length()` L202
- `.send()` L211
- `.send_json()` L225 → `.send()`
- `.send_gzipped()` L229 → `.takes_gzip()`, `.send()`
- `.send_kept()` L237 → `.send_unchanged()`, `.takes_gzip()`, `.send()`
- `.send_unchanged()` L248
- `.takes_gzip()` L254
- `.serve_page()` L257 → `.arg()`, `page()`, `.serve_static()`, `.send_kept()`
- `.serve_static()` L265 → `joined()`, `.send()`, `.send_kept()`, `unhash()`, `.serve_file()`
- `.serve_file()` L280 → `.send_unchanged()`, `.takes_gzip()`, `.send()`, `packed()`
- `.pass_on()` L297
- `.send_file_stream()` L320
- `.send_zip()` L361 → `zip_members()`
- `.websocket()` L401 → `.send_json()`, `WebSocket`
- `.log_message()` L423 → `.client()`

### `app/web/joined.py`

- `Answer` L37
- `.__init__()` L40 → `digest()`
- `.plain()` L45
- `digest()` L49
- `_files()` L61
- `_hash_assets()` L75 → `digest()`
- `_read()` L88
- `_join_scripts()` L96 → `_read()`
- `_join_styles()` L103 → `_read()`
- `_hashed()` L115
- `_keep()` L119 → `Answer`, `_hashed()`
- `_swap()` L129
- `_build()` L135 → `_hash_assets()`, `_join_scripts()`, `_join_styles()`, `_keep()`, `_swap()`, `Answer`, `_hashed()`
- `page()` L146 → `_files()`, `_build()`
- `joined()` L159
- `unhash()` L163
- `packed()` L172

### `app/web/network.py`

- `trusted_proxies()` L13 → `local_address()`
- `allowed_networks()` L32 → `local_address()`
- `note_refused()` L57

### `app/web/router.py`

- `Route` L27
- `route()` L35
- `claim()` L36 → `Route`
- `get()` L44 → `route()`
- `post()` L48 → `route()`
- `put()` L52 → `route()`
- `find()` L56

### `app/web/upstream.py`

- `Upstream` L19
- `asks()` L30
- `wrap()` L36
- `answering()` L38
- `attachment()` L59
- `content_type()` L66

### `install.sh`

- `say()` L32
- `step()` L33
- `info()` L34
- `warn()` L35
- `die()` L36
- `interactive()` L40
- `env_value()` L45
- `env_get()` L51 → `env_value()`
- `env_set()` L58
- `ask()` L71 → `env_get()`, `interactive()`, `env_set()`
- `guess_networks()` L81
- `guess_host()` L85
- `guess_roots()` L93
- `guess_root()` L104
- `guess_tz()` L112
- `configure()` L116 → `step()`, `env_set()`, `ask()`, `warn()`, `info()`
- `helper_possible()` L154 → `warn()`, `die()`
- `install_power()` L170 → `die()`
- `install_units()` L190
- `install_agent()` L208 → `step()`, `helper_possible()`, `install_power()`, `install_units()`, `info()`, `install_terminal()`
- `install_terminal()` L219 → `info()`, `install_units()`
- `connect()` L240 → `step()`, `interactive()`, `warn()`
- `discover()` L248 → `step()`, `warn()`
- `start()` L257 → `step()`, `env_get()`, `say()`
- `homelab_get()` L276 → `env_value()`
- `copy_in_place()` L281
- `use_docker()` L284
- `homelab_configure()` L290 → `step()`, `die()`, `env_set()`, `ask()`, `copy_in_place()`, `env_get()`, `info()`
- `homelab_helper()` L319 → `step()`, `helper_possible()`, `install_power()`, `install_units()`, `info()`, `install_terminal()`
- `homelab_start()` L328 → `step()`, `use_docker()`, `warn()`, `info()`
- `main()` L339 → `die()`, `connect()`, `homelab_configure()`, `homelab_helper()`, `homelab_start()`, `configure()`, `install_agent()`, `discover()`, `start()`

### `mcp/adleros-mcp.py`

- `Stay` L18
- `.redirect_request()` L20
- `headers()` L28
- `passed_on()` L41 → `headers()`
