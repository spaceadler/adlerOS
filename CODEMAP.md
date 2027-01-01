# Codemap: adleros

← [README](README.md)

> Generated from commit `5680ab2` by `scripts/codemap.py`. Regenerate it from the workspace root with `python3 scripts/codemap.py adleros`; don't edit it by hand.

## Files

Each box is a source file and its function count; an arrow means calls into that file.

```mermaid
flowchart LR
    n_tests_pages_page_mjs["tests/pages/page.mjs · 115"]
    n_app_static_bigui_js["app/static/bigui.js · 98"]
    n_app_static_windows_js["app/static/windows.js · 97"]
    n_app_static_files_js["app/static/files.js · 92"]
    n_app_static_books_js["app/static/books.js · 80"]
    n_app_static_settings_js["app/static/settings.js · 78"]
    n_app_static_podcasts_js["app/static/podcasts.js · 78"]
    n_app_static_calendar_js["app/static/calendar.js · 75"]
    n_app_static_gallery_js["app/static/gallery.js · 75"]
    n_agent_apps_py["agent/apps.py · 74"]
    n_app_static_calculator_window_js["app/static/calculator/window.js · 69"]
    n_app_features_mail_py["app/features/mail.py · 65"]
    n_app_static_terminal_js["app/static/terminal.js · 64"]
    n_app_features_news_local_py["app/features/news_local.py · 64"]
    n_app_static_mail_js["app/static/mail.js · 64"]
    n_app_static_desk_js["app/static/desk.js · 55"]
    n_app_static_tasks_js["app/static/tasks.js · 54"]
    n_app_static_web_js["app/static/web.js · 51"]
    n_app_static_journal_js["app/static/journal.js · 46"]
    n_app_static_news_js["app/static/news.js · 46"]
    n_app_static_documents_js["app/static/documents.js · 45"]
    n_app_static_store_js["app/static/store.js · 44"]
    n_app_features_gitea_py["app/features/gitea.py · 42"]
    n_app_static_clock_js["app/static/clock.js · 42"]
    n_app_mcp_tools_rest_py["app/mcp/tools_rest.py · 41"]
```

(272 smaller files not drawn.)

## Hubs

The most connected functions: where a change reaches furthest.

| Function | Where | Called by | Calls |
|---|---|---|---|
| `write_private()` | `app/core/util.py:13` | 69 | 0 |
| `locate()` | `app/features/files.py:81` | 66 | 2 |
| `get()` | `app/mcp/ask.py:66` | 65 | 1 |
| `short()` | `app/mcp/shared.py:48` | 48 | 0 |
| `install_setting()` | `app/core/settings.py:49` | 45 | 1 |
| `Failed` | `app/mcp/ask.py:13` | 37 | 0 |
| `calendar_write()` | `app/features/calendar.py:177` | 1 | 30 |
| `post()` | `app/mcp/ask.py:70` | 30 | 1 |
| `load_settings()` | `app/core/settings.py:18` | 30 | 0 |
| `place_path()` | `app/features/files.py:103` | 30 | 0 |
| `MailError` | `app/features/mail.py:55` | 29 | 0 |
| `immich_json()` | `app/features/gallery.py:44` | 28 | 1 |
| `tkShow()` | `app/static/tasks.js:197` | 20 | 7 |
| `service_url()` | `app/core/settings.py:66` | 23 | 3 |
| `ask()` | `app/features/news_local.py:593` | 1 | 24 |

```mermaid
flowchart LR
    n_app_core_util_write_private["write_private()"]
    n_app_features_files_locate["locate()"]
    n_app_mcp_ask_get["get()"]
    n_app_mcp_shared_short["short()"]
    n_app_core_settings_install_setting["install_setting()"]
    n_app_mcp_ask_failed["Failed"]
    n_app_features_calendar_calendar_write["calendar_write()"]
    n_app_mcp_ask_post["post()"]
    n_app_core_settings_load_settings["load_settings()"]
    n_app_features_files_place_path["place_path()"]
    n_app_features_mail_mailerror["MailError"]
    n_app_features_gallery_immich_json["immich_json()"]
    n_app_static_tasks_tkshow["tkShow()"]
    n_app_core_settings_service_url["service_url()"]
    n_app_features_news_local_ask["ask()"]
    n_app_core_settings_service_url --> n_app_core_settings_install_setting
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
- `.env()` L115 → `read_env()`
- `.url()` L118 → `.env()`
- `.folder()` L125
- `call()` L131
- `said()` L148
- `wait_for()` L159 → `say()`
- `Terminal` L178
- `.__init__()` L181
- `.ask()` L189
- `.yes()` L197 → `.ask()`
- `.password()` L200
- `.new_password()` L203 → `.password()`, `say()`
- `paperless()` L216 → `read_env()`, `call()`, `wait_for()`, `set_setting()`, `said()`, `say()`
- `immich()` L243 → `call()`, `wait_for()`, `said()`, `say()`, `set_setting()`
- `subsonic_ok()` L287 → `call()`
- `navidrome()` L295 → `call()`, `wait_for()`, `say()`, `said()`, `subsonic_ok()`, `set_setting()`
- `main()` L337 → `Install`, `Terminal`, `say()`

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

### `app/core/kept.py`

- `Kept` L7
- `.__init__()` L11
- `.__enter__()` L14
- `.__exit__()` L25

### `app/core/settings.py`

- `load_settings()` L18
- `save_settings()` L26 → `load_settings()`, `write_private()`
- `display_name()` L33 → `load_settings()`
- `search_url()` L37 → `load_settings()`, `service_app()`
- `install_setting()` L49 → `read_env_file()`
- `tailnet_address()` L55 → `install_setting()`
- `local_address()` L60 → `tailnet_address()`
- `service_url()` L66 → `install_setting()`, `service_app()`, `tailnet_address()`
- `migrate_settings()` L79 → `load_settings()`, `write_private()`

### `app/core/util.py`

- `stamp()` L9
- `write_private()` L13
- `read_env_file()` L21

### `app/features/airtrail.py`

- `airtrail()` L17 → `install_setting()`, `service_url()`
- `fetch()` L26 → `airtrail()`
- `airtrail_status()` L44 → `airtrail()`, `fetch()`
- `airtrail_connect()` L57 → `airtrail_status()`, `fetch()`, `write_private()`
- `named()` L69
- `flights()` L75 → `fetch()`, `named()`, `metres()`

### `app/features/alerts.py`

- `alert_settings()` L49 → `load_settings()`, `note_settings()`
- `valid_alerts()` L58 → `valid_note_settings()`
- `zone()` L63 → `install_setting()`, `load_settings()`, `named_zone()`
- `now()` L68 → `zone()`
- `load()` L72
- `keep()` L80 → `load()`, `change()`, `write_private()`
- `once()` L91 → `keep()`
- `change()` L93
- `was_told()` L104 → `load()`
- `new_ones()` L108 → `keep()`
- `change()` L112
- `daytime()` L119
- `listed()` L123
- `moment()` L129
- `coming()` L136 → `zone()`, `read()`
- `soon_events()` L145 → `calendar_events()`, `coming()`
- `read()` L146 → `now()`, `zone()`, `calendar_events()`
- `check_calendar()` L152 → `caldav()`, `alert_settings()`, `now()`, `once()`, `notify()`, `zone()`
- `ready()` L158 → `load()`, `soon_events()`, `daytime()`, `moment()`
- `check_leave()` L188 → `caldav()`, `leave_by()`, `now()`, `soon_events()`, `moment()`, `was_told()`, `leave()`, `once()`, `zone()`, `notify()`
- `check_tasks()` L209 → `now()`, `tasks_read()`, `once()`, `notify()`, `daytime()`, `was_told()`, `coming()`, `moment()`, `zone()`, `listed()`
- `read()` L213 → `zone()`, `tasks_read()`
- `ready()` L216 → `load()`, `coming()`, `moment()`, `zone()`
- `check_mail()` L238 → `accounts()`, `load()`, `arrived()`, `keep()`, `ours()`, `listed()`, `notify()`
- `check_contacts()` L261 → `now()`, `carddav()`, `daytime()`, `was_told()`, `carddav_state()`, `once()`, `notify()`
- `check_podcasts()` L276 → `abs_conn()`, `abs_json()`, `new_ones()`, `listed()`, `notify()`
- `check_videos()` L292 → `jf_conn()`, `jf_json()`, `jf_user()`, `new_ones()`, `listed()`, `notify()`
- `standing()` L307 → `keep()`
- `change()` L309
- `check_news()` L317 → `news_on()`, `standing()`, `notify()`, `news_feeds()`
- `check_sync()` L324 → `syncthing()`, `troubles()`, `standing()`, `notify()`
- `check_home()` L332 → `hass()`, `load()`, `ask()`, `notify()`, `low()`, `standing()`
- `low()` L352
- `check_documents()` L359 → `newest()`, `new_ones()`, `now()`, `deadlines()`, `notify()`
- `check_week()` L373 → `now()`, `once()`, `notify()`
- `check_year()` L380 → `now()`, `once()`, `notify()`
- `check_heat()` L387 → `device_info()`, `notify()`
- `watch()` L416 → `alert_settings()`
- `start_alerts()` L431

### `app/features/apps.py`

- `read_catalog()` L12
- `built_on()` L30
- `service_app()` L46 → `installed_apps()`
- `registry_apps()` L52
- `store_apps()` L86
- `installed_apps()` L105 → `registry_apps()`, `read_env_file()`, `read_catalog()`
- `available_apps()` L140 → `read_env_file()`, `read_catalog()`, `registry_apps()`, `store_apps()`

### `app/features/audiobookshelf.py`

- `abs_conn()` L43 → `service_url()`, `install_setting()`
- `abs_open()` L53 → `abs_conn()`
- `abs_json()` L65 → `abs_open()`
- `abs_error()` L74
- `pods_text()` L89
- `abs_progress_map()` L101
- `abs_episode()` L110
- `abs_library()` L119 → `abs_json()`, `abs_episode()`, `abs_progress_map()`
- `abs_item()` L144 → `abs_json()`, `pods_text()`, `abs_episode()`
- `abs_play()` L173 → `abs_json()`
- `abs_sync()` L189 → `abs_json()`
- `abs_podcast_library()` L202 → `abs_json()`
- `abs_subscribe()` L210 → `abs_podcast_library()`, `abs_json()`
- `abs_feed_episodes()` L237 → `abs_json()`
- `abs_download()` L256 → `abs_feed_episodes()`, `abs_json()`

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

### `app/features/calculations.py`

- `when()` L26
- `row()` L41 → `when()`
- `keep()` L52 → `row()`
- `forget()` L68
- `made()` L79
- `undated()` L85
- `most()` L91
- `days()` L98 → `made()`
- `year()` L107 → `made()`, `undated()`, `most()`, `sorted_as_made()`
- `sorted_as_made()` L130

### `app/features/caldav.py`

- `caldav()` L37 → `caldav_server()`, `root()`
- `caldav_server()` L46 → `service_url()`, `install_setting()`
- `dav()` L53
- `dav_responses()` L77
- `dav_href()` L92
- `caldav_home()` L96 → `dav()`, `dav_responses()`, `dav_href()`, `is_folder()`
- `caldav_calendars()` L123 → `is_folder()`, `calendars()`, `dav()`, `dav_responses()`
- `caldav_events()` L153 → `is_folder()`, `items()`, `caldav_item()`, `dav()`, `dav_responses()`
- `caldav_item()` L175 → `parse()`, `events()`
- `calendar_state()` L183 → `caldav()`, `caldav_home()`, `caldav_calendars()`, `caldav_events()`
- `dav_raw()` L207 → `is_folder()`, `ask()`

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

### `app/features/calls.py`

- `tail()` L22
- `keep()` L27
- `forget()` L35
- `monicas()` L44 → `monica_kept()`
- `numbers()` L58 → `carddav_state()`, `tail()`
- `made()` L67 → `numbers()`, `monicas()`, `on()`, `app_ids()`, `tail()`
- `days()` L92 → `made()`
- `year()` L97 → `made()`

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
- `contacts_links()` L343
- `contacts_link()` L351 → `contacts_links()`, `write_private()`
- `monica_for()` L361 → `monica_conn()`, `contacts_links()`, `monica_find()`
- `monica_find()` L375 → `monica_json()`, `contacts_link()`, `contact_fields_body()`
- `card_detail()` L392 → `card_by_id()`, `card_public()`, `monica_conn()`, `monica_for()`, `monica_contact()`, `monica_notes()`, `contacts_link()`, `monica_error()`
- `card_fields()` L413
- `card_write()` L438 → `carddav()`, `card_fields()`, `card_by_id()`, `dav_raw()`, `card_text()`, `contacts_links()`, `monica_conn()`, `monica_contact()`, `contact_update()`, `carddav_state()`, +3

### `app/features/channels.py`

- `watched()` L12 → `played()`
- `by_channel()` L16
- `days()` L26 → `watched()`, `by_channel()`
- `year()` L31 → `watched()`, `by_channel()`

### `app/features/clock.py`

- `standby_where()` L15
- `clock_get()` L48
- `clock_set()` L56 → `clock_get()`, `write_private()`, `keep()`

### `app/features/company.py`

- `everybody()` L25 → `carddav_state()`, `contacts_list()`
- `named()` L38 → `words_in()`
- `yours()` L46 → `accounts()`, `words_in()`
- `pictures()` L52 → `immich_json()`
- `taken()` L63
- `occasions()` L67 → `calendar_state()`, `is_birthdays()`, `expand()`, `words_in()`
- `with_you()` L91 → `words_in()`, `on()`, `app_ids()`, `everybody_or_none()`, `named()`, `yours()`
- `photos()` L98 → `words_in()`, `pictures()`, `taken()`, `picked()`
- `events()` L110 → `occasions()`
- `talked()` L115 → `made()`
- `did()` L120 → `monicas()`, `on()`, `app_ids()`
- `everybody_or_none()` L138 → `everybody()`
- `gathered()` L145
- `days()` L156 → `gathered()`, `with_you()`
- `year()` L161 → `with_you()`, `gathered()`
- `over()` L173 → `tail()`, `everybody_or_none()`, `app_ids()`, `on()`, `load()`
- `photos()` L180 → `pictures()`, `faces_of()`, `taken()`
- `events()` L186 → `named()`, `occasions()`
- `talked()` L193 → `made()`, `tail()`
- `did()` L197 → `app_ids()`, `monicas()`, `on()`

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

- `dawarich()` L17 → `service_url()`, `install_setting()`
- `dawarich_json()` L27 → `dawarich()`
- `dawarich_status()` L37 → `dawarich()`, `dawarich_json()`
- `dawarich_connect()` L51 → `dawarich_status()`, `dawarich_json()`, `write_private()`
- `last_seen()` L63 → `dawarich_json()`

### `app/features/deadlines.py`

- `deadlines()` L12 → `find_dates()`
- `document_deadlines()` L25 → `deadlines()`, `paperless_json()`
- `newest()` L29 → `paperless_json()`

### `app/features/device.py`

- `cpu_usage()` L27
- `beszel_conn()` L57 → `service_url()`, `install_setting()`
- `beszel_json()` L62
- `beszel_records()` L69 → `beszel_json()`
- `beszel_system()` L86 → `beszel_conn()`, `beszel_read()`
- `beszel_read()` L108 → `beszel_records()`, `install_setting()`
- `temp()` L122
- `mem()` L126
- `device_info()` L145 → `read_env_file()`, `cpu_usage()`, `beszel_system()`
- `backups_info()` L188

### `app/features/documents.py`

- `paperless()` L26 → `service_url()`, `install_setting()`
- `paperless_open()` L32 → `paperless()`
- `paperless_post_file()` L46 → `paperless_open()`
- `paperless_json()` L65 → `paperless_open()`
- `paperless_all()` L71 → `paperless_json()`
- `paperless_do()` L87 → `paperless_open()`
- `number()` L93
- `line()` L99
- `document_facts()` L106 → `line()`, `number()`
- `documents_change()` L128 → `documents_status()`, `document_facts()`, `number()`, `paperless_do()`, `line()`
- `documents_trash()` L146 → `paperless_json()`
- `documents_status()` L153 → `paperless()`, `paperless_json()`
- `documents_query()` L170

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

### `app/features/faces.py`

- `called()` L21
- `people()` L26 → `immich_json()`
- `picked()` L39
- `pick()` L47 → `picked()`, `write_private()`
- `faces_of()` L62 → `people()`, `picked()`, `called()`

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

- `immich()` L27 → `service_url()`, `install_setting()`
- `immich_open()` L33 → `immich()`
- `immich_json()` L44 → `immich_open()`
- `gallery_query()` L49
- `gallery_status()` L72 → `immich()`, `install_setting()`, `immich_json()`
- `gallery_asset_lite()` L99

### `app/features/gitea.py`

- `Stay` L28
- `.redirect_request()` L30
- `gitea()` L37 → `install_setting()`, `service_url()`
- `asked()` L47 → `gitea()`
- `gitea_status()` L59 → `gitea()`, `asked()`
- `gitea_connect()` L72 → `gitea_status()`, `install_setting()`, `service_url()`, `asked()`, `write_private()`
- `real()` L95
- `way()` L101
- `number()` L108
- `words()` L114
- `who()` L120
- `lite()` L126
- `pages()` L132 → `asked()`
- `repositories()` L144 → `pages()`, `lite()`
- `starred()` L150 → `asked()`, `real()`
- `text_of()` L160
- `look()` L170 → `real()`, `way()`, `asked()`, `text_of()`
- `repository()` L187 → `real()`, `asked()`, `lite()`, `starred()`, `pages()`, `look()`
- `picture()` L208 → `asked()`, `real()`, `way()`
- `one()` L219 → `who()`
- `commits()` L225 → `asked()`, `number()`, `real()`, `one()`
- `shown()` L230
- `commit()` L234 → `real()`, `asked()`, `one()`, `shown()`
- `releases()` L243 → `real()`, `asked()`, `pages()`
- `issue_lite()` L252 → `who()`
- `issues()` L258 → `asked()`, `number()`, `real()`, `words()`, `issue_lite()`
- `issue()` L266 → `number()`, `real()`, `asked()`, `issue_lite()`, `who()`
- `pull_diff()` L276 → `asked()`, `number()`, `real()`, `shown()`
- `happened()` L287 → `who()`
- `lately()` L308 → `asked()`, `number()`
- `notifications()` L323 → `asked()`
- `moments()` L333
- `yours()` L337 → `asked()`
- `touched()` L348 → `pages()`
- `committed()` L353
- `of()` L358 → `pages()`, `real()`, `who()`, `one()`
- `did()` L374 → `who()`, `pages()`
- `add()` L379
- `released()` L394 → `pages()`, `real()`
- `days()` L404 → `moments()`, `yours()`, `touched()`, `committed()`, `did()`
- `year()` L414 → `moments()`, `yours()`, `touched()`, `committed()`, `did()`
- `change()` L445 → `asked()`, `real()`, `words()`, `number()`

### `app/features/hass.py`

- `Stay` L68
- `.redirect_request()` L70
- `hass()` L77 → `install_setting()`, `found_hass()`
- `found_hass()` L87 → `service_url()`
- `ask_open()` L92 → `hass()`
- `ask()` L101 → `ask_open()`
- `hass_status()` L106 → `hass()`, `install_setting()`
- `hass_connect()` L111 → `install_setting()`, `found_hass()`, `ask()`, `write_private()`
- `rooms()` L141 → `ask()`
- `device()` L156
- `hass_home()` L162 → `ask()`, `rooms()`, `device()`, `favourites()`
- `service_for()` L173
- `hass_do()` L194 → `service_for()`, `ask()`
- `hass_history()` L200 → `ask()`
- `favourites()` L210
- `favourite()` L218 → `write_private()`, `favourites()`
- `hass_picture()` L225 → `ask_open()`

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

- `collection_name()` L13
- `collections()` L20 → `read_catalog()`, `collection_name()`
- `placements()` L34 → `load_settings()`
- `placed()` L42 → `placements()`
- `collection_choices()` L49 → `read_catalog()`, `collection_name()`
- `app_order()` L58 → `load_settings()`
- `own_apps()` L64
- `dock_pins()` L82 → `load_settings()`, `save_settings()`, `installed_apps()`
- `app_folders()` L104 → `load_settings()`, `installed_apps()`
- `dock_icon_path()` L121
- `valid_search_url()` L131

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

### `app/features/house_days.py`

- `devices()` L30 → `rooms()`, `ask()`
- `counted()` L44
- `ask_day()` L60 → `ask()`, `counted()`
- `house_zone()` L76 → `ask()`, `named_zone()`
- `count_days()` L81 → `house_zone()`, `devices()`, `ask_day()`
- `house_keeper()` L96 → `hass()`, `count_days()`
- `did()` L112 → `hass()`, `house_zone()`, `devices()`, `ask_day()`
- `by_device()` L132
- `days()` L140 → `by_device()`, `did()`
- `year()` L147 → `did()`, `by_device()`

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

- `has()` L26
- `events()` L32 → `calendar_state()`, `has()`, `expand()`
- `tasks()` L56 → `tasks_read()`
- `people()` L60 → `card_public()`, `carddav_state()`, `contacts_list()`, `has()`
- `notes()` L76 → `vault_list()`, `vault_search()`
- `mail()` L82 → `accounts()`
- `ask()` L88 → `find()`
- `listed()` L101 → `ask()`
- `things()` L112 → `has()`
- `of_trips()` L123 → `load()`, `things()`
- `of_places()` L128 → `listed()`, `places_all()`, `things()`
- `of_recipes()` L133 → `listed()`, `things()`
- `of_code()` L137 → `listed()`, `things()`
- `of_torrents()` L141 → `listed()`, `things()`
- `of_documents()` L145 → `paperless_json()`
- `inside()` L154 → `named_zone()`

### `app/features/iptv.py`

- `iptv_settings()` L33
- `iptv_save()` L43 → `write_private()`
- `iptv_sign()` L48
- `iptv_via()` L52 → `iptv_sign()`
- `iptv_fetch()` L56 → `open_outside()`
- `iptv_read_list()` L62 → `locate()`, `iptv_fetch()`
- `iptv_parse()` L75
- `iptv_channels()` L93 → `connected()`, `channels()`, `iptv_read_list()`, `iptv_settings()`, `viniplay()`
- `iptv_channel()` L121 → `iptv_channels()`
- `iptv_rewrite()` L126
- `via()` L128 → `iptv_via()`

### `app/features/iptv_sources.py`

- `shown()` L29
- `kept()` L37 → `asked()`
- `listed()` L43 → `iptv_settings()`, `kept()`, `shown()`, `iptv_channels()`, `shows()`
- `named_guide()` L56
- `looked()` L63 → `iptv_fetch()`
- `file_of()` L74 → `locate()`
- `give()` L90 → `kept()`, `opened()`
- `playlist()` L106 → `iptv_read_list()`, `iptv_parse()`, `file_of()`, `give()`, `named_guide()`
- `add()` L118 → `give()`, `playlist()`, `file_of()`, `looked()`, `kept()`, `read_all()`, `listed()`
- `take()` L156 → `opened()`
- `remove()` L161 → `kept()`, `read_all()`, `take()`, `listed()`
- `move()` L171 → `iptv_settings()`, `playlist()`, `read_all()`, `listed()`
- `moving()` L176
- `again()` L200 → `read_all()`, `listed()`
- `read_all()` L211
- `_reading()` L223 → `asked()`, `_settle()`, `forget()`, `iptv_channels()`
- `_settle()` L250 → `kept()`, `iptv_settings()`, `iptv_save()`, `opened()`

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

### `app/features/kept_counts.py`

- `count_torrents()` L28 → `everything()`
- `count_synced()` L41 → `install_setting()`, `load_settings()`, `named_zone()`, `asked()`
- `count_all()` L68
- `counts_keeper()` L79 → `count_all()`
- `rows()` L89 → `count_all()`
- `came()` L101 → `rows()`
- `torrent_days()` L108 → `came()`
- `torrent_year()` L113 → `came()`, `torrent_days()`
- `called()` L125 → `asked()`, `called()`
- `synced()` L133 → `called()`, `rows()`
- `sync_days()` L144 → `synced()`
- `sync_year()` L148 → `synced()`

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

- `span()` L24
- `events()` L32 → `calendar_events()`, `is_birthdays()`
- `tasks()` L37 → `span()`, `tasks_done()`
- `photos()` L42 → `span()`, `immich_json()`, `gallery_asset_lite()`
- `places()` L54 → `span()`, `between()`
- `heard()` L63 → `listens()`, `played()`
- `time()` L80 → `spent()`
- `journal()` L87 → `numbers()`
- `notes()` L93 → `ticked()`
- `counted()` L99
- `look()` L102
- `videos()` L116 → `counted()`, `played()`
- `lookback()` L129 → `named_zone()`, `span()`

### `app/features/mail.py`

- `MailError` L55
- `accounts()` L68
- `account_public()` L77 → `smtp_of()`, `addresses()`
- `smtp_of()` L88
- `addresses()` L96
- `account()` L101 → `accounts()`, `MailError`
- `connect()` L108 → `accounts()`, `MailError`, `log_in()`, `log_out()`, `why()`, `write_private()`, `forget()`, `account_public()`
- `field()` L111 → `MailError`
- `disconnect()` L171 → `account()`, `write_private()`, `accounts()`, `all_pins()`, `forget()`
- `Box` L184
- `.drop()` L195 → `log_out()`
- `forget()` L204
- `log_in()` L216 → `MailError`, `log_out()`
- `log_out()` L246
- `why()` L254
- `with_box()` L269 → `account()`, `Box`, `MailError`, `log_in()`, `work()`, `why()`
- `quoted()` L306
- `good()` L311 → `MailError`
- `choose()` L319 → `MailError`, `quoted()`
- `folders_in()` L350 → `folder_name()`
- `folders()` L383 → `with_box()`
- `work()` L384 → `folders_in()`, `good()`, `quoted()`
- `to_text()` L397
- `decoded()` L406 → `to_text()`
- `named()` L418
- `people()` L459 → `decoded()`, `named()`, `rejoined()`
- `when()` L466
- `header_facts()` L474 → `decoded()`, `people()`, `when()`
- `fetched()` L479
- `listed()` L498 → `header_facts()`, `when()`
- `with_them()` L515 → `quoted()`
- `searching()` L521 → `with_them()`, `quoted()`
- `look()` L538 → `searching()`, `good()`
- `messages()` L552 → `with_box()`
- `work()` L557 → `choose()`, `look()`, `pins()`, `keep_pins()`, `good()`, `fetched()`, `listed()`
- `find()` L588 → `found_in()`
- `between()` L593 → `found_in()`
- `found_in()` L599 → `with_box()`
- `work()` L600 → `folders_in()`, `good()`, `choose()`, `look()`, `fetched()`, `listed()`
- `unread()` L615 → `with_box()`
- `work()` L617 → `folders_in()`, `good()`, `choose()`, `fetched()`, `listed()`
- `arrived()` L632 → `with_box()`
- `work()` L641 → `choose()`, `good()`, `fetched()`, `listed()`
- `raw_message()` L660 → `MailError`, `with_box()`
- `work()` L669 → `choose()`, `fetched()`, `good()`, `MailError`
- `numbers()` L688 → `MailError`
- `mark()` L698 → `numbers()`, `with_box()`
- `work()` L701 → `choose()`, `good()`
- `all_pins()` L711
- `pins()` L719 → `all_pins()`
- `keep_pins()` L725 → `change()`, `pins()`, `all_pins()`, `write_private()`
- `pin()` L735 → `numbers()`, `with_box()`
- `change()` L738 → `MailError`
- `work()` L744 → `choose()`, `keep_pins()`
- `take_out()` L750 → `good()`
- `put()` L763 → `good()`, `quoted()`, `take_out()`
- `move()` L773 → `numbers()`, `with_box()`
- `work()` L776 → `folders_in()`, `good()`, `MailError`, `choose()`, `put()`
- `delete()` L784 → `numbers()`, `with_box()`
- `work()` L789 → `folders_in()`, `good()`, `MailError`, `choose()`, `take_out()`, `put()`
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
- `recipients()` L46 → `named()`, `in_ascii()`, `MailError`, `Address`
- `original()` L63 → `Message`, `raw_message()`, `spot()`
- `spot()` L71
- `thread()` L75
- `compose()` L88 → `thread()`, `attach()`, `addresses()`, `MailError`, `in_ascii()`, `written()`, `recipients()`, `Address`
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

### `app/features/memos.py`

- `memos()` L12 → `locate()`
- `days()` L28 → `memos()`
- `year()` L33 → `memos()`

### `app/features/monica.py`

- `monica_conn()` L24 → `service_url()`
- `monica_json()` L35 → `monica_conn()`, `monica_forget()`
- `monica_kept()` L64 → `monica_conn()`, `monica_json()`
- `monica_forget()` L79
- `monica_contact()` L91 → `monica_kept()`
- `monica_notes()` L96 → `monica_kept()`
- `monica_error()` L101
- `contacts_status()` L122 → `monica_conn()`, `monica_json()`
- `contacts_connect()` L139 → `monica_conn()`, `monica_json()`, `monica_error()`, `write_private()`
- `contact_card()` L158
- `contacts_list()` L169 → `monica_json()`, `contact_card()`
- `contact_detail()` L180 → `monica_contact()`, `contact_card()`, `monica_notes()`, `monica_conn()`
- `contact_fields_body()` L198
- `contact_update()` L220 → `contact_fields_body()`, `monica_json()`
- `contacts_write()` L241 → `contact_fields_body()`, `monica_json()`, `contact_update()`

### `app/features/monica_more.py`

- `words()` L43
- `relation()` L47 → `words()`
- `on()` L52
- `app_ids()` L58 → `carddav_state()`, `contacts_links()`
- `find()` L74
- `who()` L82 → `find()`, `monica_conn()`
- `person_of()` L89 → `card_by_id()`, `monica_for()`
- `next_day()` L106
- `read_reminder()` L126 → `next_day()`, `on()`
- `read_conversation()` L132 → `on()`
- `read_event()` L138 → `on()`, `words()`
- `amount()` L144
- `light()` L168
- `about()` L175 → `relation()`, `who()`, `on()`
- `day_in()` L201 → `named_zone()`
- `person_more()` L205 → `person_of()`, `monica_contact()`, `app_ids()`, `day_in()`, `monica_conn()`, `about()`, `monica_kept()`, `monica_error()`, `on()`
- `ask()` L213 → `monica_kept()`
- `life()` L220 → `monica_kept()`, `read_event()`
- `tried()` L229 → `ask()`, `life()`, `monica_error()`
- `choices()` L246 → `monica_kept()`, `relation()`, `words()`
- `every()` L248 → `monica_kept()`
- `reminders_soon()` L261 → `monica_conn()`, `app_ids()`, `day_in()`, `monica_kept()`, `on()`, `read_reminder()`, `who()`
- `text()` L281
- `date()` L291
- `number()` L301
- `one_of()` L310
- `an_id()` L316
- `build_activity()` L325 → `date()`, `text()`, `an_id()`, `person_of()`
- `event_types()` L356 → `monica_kept()`
- `save_event()` L367 → `event_types()`, `monica_json()`
- `relate()` L392 → `an_id()`, `monica_json()`, `person_of()`, `text()`
- `say_messages()` L414 → `an_id()`, `text()`, `monica_json()`, `on()`
- `meet()` L433 → `date()`, `text()`, `person_of()`, `monica_json()`
- `more_save()` L454 → `an_id()`, `person_of()`, `monica_json()`, `text()`, `relate()`, `save_event()`, `say_messages()`
- `more_delete()` L483 → `an_id()`, `monica_json()`, `person_of()`
- `file_add()` L496 → `one_of()`, `text()`, `person_of()`, `monica_json()`
- `photo()` L513 → `monica_json()`

### `app/features/mood.py`

- `tracker()` L37
- `nomie()` L53 → `tailnet_address()`, `service_app()`, `install_setting()`
- `couch()` L64 → `nomie()`
- `connected()` L74 → `nomie()`
- `own()` L78
- `documents()` L86 → `connected()`, `own()`, `nomie()`, `couch()`
- `rewrite()` L105 → `connected()`, `own()`, `how()`, `write_private()`, `couch()`
- `mood_status()` L132 → `nomie()`, `couch()`
- `mood_connect()` L146 → `mood_status()`, `nomie()`, `couch()`, `write_private()`
- `number()` L163
- `read()` L177 → `number()`
- `books()` L184
- `entries()` L188 → `books()`, `documents()`, `read()`
- `trackers()` L207 → `documents()`, `number()`
- `scored()` L223 → `documents()`
- `add()` L240 → `scored()`, `rewrite()`, `touched()`, `read()`
- `remove()` L268 → `books()`, `documents()`, `rewrite()`, `touched()`
- `touched()` L276 → `rewrite()`
- `tracker_change()` L281 → `rewrite()`, `number()`, `tracker()`, `trackers()`
- `how()` L285
- `summed()` L317
- `days()` L331 → `trackers()`, `entries()`, `summed()`
- `year()` L338 → `trackers()`, `entries()`, `summed()`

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

- `navidrome()` L30 → `install_setting()`, `service_url()`
- `navidrome_call()` L40
- `navidrome_id()` L52 → `navidrome_call()`
- `navidrome_scrobble()` L69 → `navidrome()`
- `send()` L78 → `navidrome_id()`, `navidrome_call()`
- `navidrome_matcher()` L88
- `close()` L103
- `artists()` L106
- `best()` L110 → `artists()`, `close()`
- `score()` L113
- `match()` L120 → `close()`, `best()`, `artists()`
- `navidrome_songs()` L137 → `navidrome_call()`
- `music_favorites()` L162
- `save_favorites()` L174 → `write_private()`
- `navidrome_seen()` L178 → `music_favorites()`, `save_favorites()`
- `music_favorite()` L188 → `music_favorites()`, `save_favorites()`, `navidrome()`
- `send()` L203 → `navidrome_id()`, `navidrome_call()`, `navidrome_seen()`
- `navidrome_sync()` L221 → `navidrome()`, `navidrome_call()`, `navidrome_bring()`
- `navidrome_bring()` L245 → `navidrome_matcher()`, `navidrome_songs()`, `match()`, `navidrome_call()`, `music_favorites()`, `save_favorites()`, `navidrome_id()`
- `music_counts()` L297

### `app/features/news.py`

- `Stay` L31
- `.redirect_request()` L33
- `miniflux()` L40 → `install_setting()`, `found_miniflux()`
- `found_miniflux()` L50 → `service_url()`
- `ask()` L55 → `news_alone()`, `ask()`, `miniflux()`
- `news_alone()` L71 → `local_on()`, `miniflux()`
- `news_on()` L76 → `local_on()`, `miniflux()`
- `said()` L80
- `news_status()` L88 → `miniflux()`, `news_alone()`, `folder_shown()`, `opml_file()`, `install_setting()`
- `news_connect()` L95 → `install_setting()`, `found_miniflux()`, `ask()`, `write_private()`
- `news_feeds()` L123 → `ask()`
- `Pictures` L139
- `.handle_starttag()` L143
- `beside()` L149
- `picture_of()` L155 → `Pictures`, `beside()`, `joined()`
- `about()` L165 → `beside()`, `picture_of()`
- `news_entries()` L174 → `ask()`, `about()`
- `Article` L194
- `.__init__()` L199 → `.__init__()`
- `.picture()` L203 → `.picture()`
- `.handle_starttag()` L207 → `joined()`, `.handle_starttag()`, `.handle_data()`, `.handle_endtag()`
- `joined()` L222
- `news_page()` L234 → `ask()`, `Article`, `beside()`, `.picture()`
- `news_picture()` L250 → `miniflux()`
- `news_icon()` L260 → `ask()`
- `news_star()` L272 → `ask()`
- `news_read_all()` L278 → `ask()`
- `news_add()` L288 → `ask()`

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
- `keep_entries()` L355 → `db()`, `words_of()`
- `look_at()` L370 → `sql()`, `fetch()`, `keep_entries()`, `read_feed()`, `look_for_icon()`
- `failed()` L396 → `db()`, `why_not()`
- `look()` L403 → `marks()`, `sql()`, `failed()`
- `look_for_icon()` L415 → `sql()`, `fetch()`, `.of()`
- `page_text()` L440
- `Links` L448
- `.__init__()` L451
- `.of()` L460 → `page_text()`
- `discover()` L466 → `fetch()`, `NewsError`, `why_not()`, `read_feed()`, `.of()`
- `Page` L494
- `.handle_starttag()` L506
- `.handle_startendtag()` L522 → `.handle_starttag()`
- `text_in()` L542
- `html_in()` L548 → `attrs_in()`
- `attrs_in()` L556
- `whole_article()` L563 → `Page`, `page_text()`, `text_in()`, `NewsError`, `html_in()`, `words_of()`
- `ask()` L593 → `followed()`, `number_of()`, `feeds_now()`, `sql()`, `entries()`, `entry()`, `shaped()`, `fetch_article()`, `marks()`, `refresh()`, +14
- `feeds_now()` L666 → `sql()`, `followed()`, `number_of()`
- `the_feed()` L678 → `followed()`, `NewsError`
- `entry()` L685 → `sql()`, `NewsError`
- `shaped()` L692
- `entries()` L700 → `marks()`, `sql()`, `shaped()`
- `fetch_article()` L716 → `NewsError`, `followed()`, `fetch()`, `why_not()`, `whole_article()`
- `follow()` L727 → `followed()`, `number_of()`, `NewsError`, `fetch()`, `read_feed()`, `why_not()`, `opml()`, `group_in()`, `opml_save()`, `keep_entries()`, +2
- `change()` L750 → `opml()`, `number_of()`, `outlines()`, `NewsError`, `group_in()`, `opml_save()`, `sql()`
- `drop_category()` L770 → `opml()`, `outlines()`, `NewsError`, `named()`, `opml_save()`
- `bring_in()` L781 → `opml()`, `outlines()`, `group_in()`, `opml_save()`
- `refresh()` L799 → `look()`
- `news_keeper()` L806 → `opml_file()`, `sql()`, `followed()`, `look()`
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

- `note_settings()` L44 → `load_settings()`
- `valid_note_settings()` L54 → `recipients()`
- `note_state()` L68 → `accounts()`, `addresses()`, `note_settings()`
- `ours()` L73 → `accounts()`, `addresses()`
- `tell()` L79 → `note_settings()`, `open_lately()`
- `write()` L90
- `send_notes()` L99 → `note_settings()`, `accounts()`, `MailError`, `addresses()`, `write()`, `compose()`, `hand_over()`
- `hold()` L115
- `sender()` L128 → `hold()`, `note_settings()`, `send_notes()`
- `start_notes_mail()` L152

### `app/features/notifications.py`

- `load_notifications()` L34
- `notify()` L42 → `load_notifications()`, `write_private()`, `tell()`
- `update_notifications()` L54 → `load_notifications()`, `write_private()`
- `Watcher` L66
- `.__init__()` L70
- `.apps()` L78 → `installed_apps()`, `app_status()`, `notify()`
- `.jobs()` L94 → `read_job()`, `available_apps()`, `installed_apps()`, `notify()`, `load_actions()`
- `.machine()` L124 → `device_info()`, `notify()`
- `.updates()` L133 → `image_updates()`, `notify()`
- `.run()` L145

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
- `refresh()` L162 → `opened`, `fetch()`, `work_out()`, `towns()`
- `photos()` L184 → `immich_json()`
- `towns()` L196 → `opened`, `photos()`, `metres()`
- `places_keeper()` L216 → `dawarich()`, `refresh()`
- `called()` L229
- `nights_in()` L233
- `places_all()` L244 → `opened`, `nights_in()`, `called()`
- `path_length()` L269 → `metres()`
- `day()` L273 → `opened`, `path_length()`, `called()`
- `stretch()` L299 → `opened`, `called()`, `metres()`
- `place()` L358 → `opened`, `metres()`, `photos()`, `called()`
- `events_at()` L378 → `named_zone()`, `opened`, `calendar_events()`
- `change()` L398 → `opened`
- `merge()` L414 → `opened`
- `began()` L426 → `opened`
- `between()` L433 → `dawarich()`, `refresh()`, `opened`, `called()`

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

### `app/features/recipes.py`

- `mealie()` L21 → `install_setting()`, `service_url()`
- `asked()` L30 → `mealie()`
- `recipes_status()` L43 → `mealie()`, `asked()`
- `recipes_connect()` L57 → `recipes_status()`, `asked()`, `write_private()`
- `lite()` L69
- `everything()` L74 → `asked()`, `lite()`
- `slug_of()` L79
- `named()` L85
- `recipe()` L89 → `asked()`, `slug_of()`, `named()`, `lite()`
- `photo()` L99 → `asked()`
- `plan()` L105 → `asked()`, `lite()`, `named()`
- `cooked()` L114 → `everything()`
- `days()` L129 → `cooked()`, `plan()`
- `year()` L135 → `cooked()`, `plan()`
- `shopping()` L148 → `asked()`, `named()`
- `real()` L156
- `words()` L162
- `change()` L168 → `words()`, `asked()`, `real()`, `slug_of()`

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

### `app/features/shots.py`

- `line()` L31
- `spots_of()` L43 → `metres()`
- `wrong_ones()` L55 → `metres()`, `spots_of()`
- `refresh_shots()` L85 → `wrong_ones()`, `opened`, `immich_json()`, `line()`
- `shots_keeper()` L118 → `refresh_shots()`
- `taken()` L132 → `opened`, `metres()`
- `on_the_map()` L142 → `metres()`
- `whole()` L157 → `stretch()`, `taken()`, `on_the_map()`
- `towns_seen()` L173 → `taken()`

### `app/features/status.py`

- `_up()` L19 → `local_address()`
- `app_status()` L40 → `port_status()`
- `port_status()` L48

### `app/features/sync_conflicts.py`

- `marked()` L30
- `guesses()` L41 → `places_on()`, `place_host()`
- `tops()` L55 → `places_on()`, `below()`
- `below()` L64 → `locate()`
- `seen_folders()` L72 → `asked()`, `at_one_of()`, `guesses()`, `tops()`
- `at_one_of()` L90 → `locate()`, `marked()`, `place_path()`
- `walk()` L100
- `main_of()` L115
- `stamp()` L120
- `conflict()` L128 → `main_of()`, `file_kind()`, `place_path()`, `stamp()`
- `look_round()` L139 → `asked()`, `called()`, `seen_folders()`, `walk()`, `locate()`, `conflict()`
- `conflicts()` L159 → `locate()`
- `found()` L168 → `locate()`, `seen_folders()`, `place_path()`, `real_inside()`
- `real_inside()` L178 → `place_host()`, `place_path()`
- `text_in()` L188
- `beside()` L199
- `pair()` L210 → `found()`, `conflict()`, `asked()`, `called()`, `main_of()`, `text_in()`, `beside()`
- `take_name()` L220
- `keep_one()` L236 → `found()`, `main_of()`, `stamp()`, `to_trash()`, `take_name()`, `place_path()`

### `app/features/syncthing.py`

- `Stay` L34
- `.redirect_request()` L36
- `kept()` L43
- `keep()` L51 → `write_private()`, `kept()`
- `syncthing()` L55 → `kept()`, `install_setting()`, `service_url()`
- `asked()` L61 → `syncthing()`
- `syncthing_status()` L72 → `syncthing()`, `asked()`
- `syncthing_connect()` L86 → `asked()`, `keep()`, `syncthing_status()`, `install_setting()`, `service_url()`
- `when()` L110
- `why()` L114
- `called()` L123
- `reach()` L129
- `state_of()` L145
- `folder_status()` L158 → `asked()`, `why()`
- `folder_lite()` L167 → `state_of()`, `when()`, `version_number()`
- `version_number()` L176
- `asking()` L185 → `kept()`, `asked()`
- `_count()` L200 → `asked()`
- `shares()` L213 → `syncthing()`
- `everything()` L228 → `called()`, `reach()`, `when()`, `folder_lite()`
- `config_of()` L251 → `asked()`
- `patch()` L261 → `asked()`
- `folder()` L265 → `asked()`, `config_of()`, `called()`, `folder_lite()`, `folder_status()`, `shares()`, `why()`
- `changes()` L292 → `asked()`, `called()`
- `words()` L305
- `device_id()` L311 → `asked()`, `words()`
- `add_device()` L319 → `device_id()`, `words()`, `asked()`, `unignore()`
- `unignore()` L331 → `kept()`, `keep()`
- `share()` L337 → `config_of()`, `patch()`
- `offered()` L346 → `asked()`
- `inside()` L353
- `accept_folder()` L358 → `asked()`, `offered()`, `share()`, `words()`, `inside()`
- `ignore_folder()` L373 → `config_of()`, `offered()`, `patch()`
- `set_folder()` L380 → `config_of()`, `words()`, `patch()`
- `set_ignores()` L402 → `config_of()`, `asked()`
- `rescan()` L415 → `config_of()`, `asked()`
- `pause()` L427 → `config_of()`, `patch()`, `asked()`
- `its_type()` L439 → `config_of()`
- `change()` L444 → `pause()`, `rescan()`, `add_device()`, `device_id()`, `words()`, `keep()`, `kept()`, `asked()`, `unignore()`, `accept_folder()`, +6
- `troubles()` L497 → `asked()`, `folder_status()`, `state_of()`, `asking()`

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
- `board_of()` L203 → `vk()`, `vk_task()`
- `tasks_read()` L221 → `tasks_connected()`, `tasks_read_local()`, `vk_projects()`, `vk_all()`, `vk_id()`, `board_of()`, `vk_task()`, `vk_date()`
- `tasks_done()` L257 → `tasks_connected()`, `vk_all()`, `vk_task()`, `tasks_local()`
- `tasks_read_local()` L278 → `tasks_local()`, `local_projects()`
- `tasks_by_id()` L312 → `tasks_connected()`, `tasks_local()`, `vk()`, `vk_id()`, `vk_task()`
- `ask()` L319 → `vk()`, `vk_id()`, `vk_task()`
- `bucket_places()` L334
- `tasks_write()` L351 → `tasks_connected()`, `tasks_local()`, `tasks_write_local()`, `tasks_local_save()`, `vk_id()`, `task_fields()`, `vk_body()`, `vk()`, `vk_projects()`, `vk_task()`, +2
- `task_next_due()` L471
- `tasks_write_local()` L491 → `task_fields()`, `local_id()`, `task_next_due()`, `links_gone()`, `local_projects()`, `bucket_places()`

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

- `mail()` L15 → `accounts()`, `unread()`
- `ask()` L21 → `unread()`
- `falls()` L35
- `birthdays()` L44 → `carddav_state()`, `falls()`
- `people()` L57 → `reminders_soon()`
- `today()` L65 → `named_zone()`

### `app/features/together.py`

- `mail()` L21 → `accounts()`, `between()`
- `ask()` L26 → `between()`
- `called()` L40 → `words_in()`, `carddav_state()`
- `says()` L53 → `words_in()`
- `events()` L62 → `called()`, `says()`, `calendar_state()`, `is_birthdays()`, `expand()`
- `photos()` L87 → `faces_of()`, `immich_json()`, `gallery_asset_lite()`
- `together()` L103 → `named_zone()`, `over()`, `photos()`

### `app/features/torrents.py`

- `Refused` L39
- `Stay` L44
- `.redirect_request()` L46
- `kept()` L55
- `qbittorrent()` L63 → `kept()`, `install_setting()`, `service_url()`
- `_send()` L70
- `_log_in()` L76 → `_send()`, `Refused`
- `_in()` L94 → `_log_in()`, `Refused`
- `asked()` L109 → `qbittorrent()`, `_in()`, `_send()`
- `told()` L128 → `asked()`
- `status()` L132 → `qbittorrent()`, `kept()`, `asked()`
- `again()` L147 → `status()`
- `connect()` L154 → `again()`, `install_setting()`, `service_url()`, `kept()`, `_log_in()`, `write_private()`, `status()`
- `lite()` L183
- `everything()` L191 → `qbittorrent()`, `told()`
- `torrents()` L202 → `everything()`, `lite()`
- `raw()` L211 → `everything()`, `real()`, `Gone`
- `Gone` L218
- `torrent()` L225 → `raw()`, `told()`, `lite()`
- `place()` L237 → `raw()`, `place_host()`, `kept()`, `asked()`, `place_on()`, `locate()`, `place_path()`
- `real()` L264
- `words()` L270
- `yes()` L276
- `speed()` L282
- `_end()` L288
- `torrent_id()` L306 → `_end()`
- `magnet_id()` L325
- `fetched()` L334 → `open_outside()`
- `add()` L353 → `words()`, `yes()`, `fetched()`, `magnet_id()`, `torrent_id()`, `everything()`, `asked()`
- `change()` L403 → `_change()`
- `_change()` L414 → `real()`, `_in()`, `qbittorrent()`, `asked()`, `torrents()`, `speed()`, `raw()`, `words()`, `everything()`, `yes()`, +5

### `app/features/transfers.py`

- `start_task()` L22
- `run()` L30 → `work()`
- `tree_size()` L42
- `copy_item()` L55
- `remove_item()` L73
- `transfer()` L80 → `start_task()`, `place_path()`, `links_moved()`, `unique_name()`
- `moved()` L84 → `place_path()`, `links_moved()`
- `work()` L101 → `tree_size()`, `unique_name()`, `copy_item()`, `remove_item()`, `moved()`

### `app/features/trips.py`

- `load()` L30
- `save()` L39 → `write_private()`
- `days_of()` L43
- `fields()` L50 → `days_of()`
- `change()` L67 → `load()`, `stamp()`, `fields()`, `days_of()`, `save()`, `links_gone()`
- `one()` L94 → `load()`
- `towns_in()` L101 → `opened`, `towns_seen()`
- `overlap()` L113
- `maybe()` L117 → `places_all()`, `metres()`, `opened`, `taken()`, `overlap()`
- `trips()` L161 → `load()`, `towns_in()`, `maybe()`
- `where()` L178 → `one()`, `whole()`
- `part()` L183 → `one()`
- `cover()` L191 → `one()`, `immich_json()`
- `year()` L206 → `load()`, `overlap()`, `top()`
- `days()` L216 → `load()`, `overlap()`

### `app/features/updates.py`

- `normalize_image()` L17
- `image_updates()` L31 → `service_app()`, `local_address()`, `normalize_image()`

### `app/features/videos.py`

- `jf_conn()` L36 → `service_url()`
- `jf_open()` L46 → `jf_conn()`
- `jf_json()` L59 → `jf_open()`
- `jf_error()` L68
- `jf_user()` L76 → `jf_conn()`
- `jf_item()` L83
- `jf_home()` L99 → `jf_user()`, `jf_json()`, `jf_item()`
- `jf_library()` L121 → `jf_user()`, `jf_json()`, `jf_item()`
- `jf_detail()` L129 → `jf_user()`, `jf_item()`, `jf_json()`, `jf_library()`
- `jf_search()` L144 → `jf_user()`, `jf_json()`, `jf_item()`
- `videos_status()` L150 → `jf_conn()`, `videos_roots()`, `jf_json()`
- `videos_connect()` L168 → `jf_conn()`, `jf_json()`, `write_private()`
- `videos_roots()` L194 → `places_on()`, `install_setting()`, `locate()`
- `videos_progress()` L207
- `videos_local_item()` L215
- `videos_local()` L222 → `videos_progress()`, `videos_roots()`, `pods_natural()`, `videos_local_item()`
- `videos_progress_set()` L253 → `locate()`, `videos_progress()`, `write_private()`, `jf_user()`, `jf_json()`

### `app/features/vikunja.py`

- `vikunja()` L29 → `service_url()`, `install_setting()`
- `vk()` L37 → `vikunja()`
- `vk_all()` L66 → `vk()`
- `task_text()` L80
- `task_html()` L93
- `vk_date()` L99
- `vk_task()` L106 → `task_text()`, `vk_date()`
- `vk_projects()` L125 → `vk()`
- `vk_id()` L140

### `app/features/viniplay.py`

- `viniplay()` L27 → `install_setting()`, `service_url()`
- `connected()` L39 → `viniplay()`
- `_send()` L44
- `_log_in()` L49 → `_send()`
- `opened()` L59 → `viniplay()`, `_log_in()`, `_send()`
- `asked()` L82 → `opened()`
- `viniplay_status()` L87 → `viniplay()`, `connected()`, `asked()`
- `viniplay_connect()` L103 → `viniplay_status()`, `viniplay()`, `asked()`, `write_private()`
- `_seconds()` L123
- `_shows()` L127 → `_seconds()`
- `_everything()` L140 → `viniplay()`, `asked()`, `_address()`, `_shows()`
- `forget()` L156
- `_address()` L161
- `channels()` L171 → `_everything()`, `_public()`
- `shows()` L184 → `_everything()`
- `now_and_next()` L189 → `shows()`
- `has_guide()` L193 → `_everything()`
- `recordings()` L200 → `asked()`
- `one()` L207
- `_iso()` L215
- `_schedule()` L227 → `asked()`
- `record()` L246 → `shows()`, `_iso()`, `_schedule()`
- `change()` L271 → `asked()`
- `recording()` L279 → `asked()`, `opened()`

### `app/features/wallpaper.py`

- `wallpaper_dirs()` L10 → `install_setting()`, `locate()`
- `custom_wallpapers()` L19 → `wallpaper_dirs()`
- `wallpaper_options()` L34 → `custom_wallpapers()`
- `wallpaper_path()` L41 → `custom_wallpapers()`
- `selected_wallpaper_id()` L49 → `load_settings()`, `wallpaper_path()`, `custom_wallpapers()`

### `app/features/websearch.py`

- `SearchError` L42
- `NoFourget` L46
- `engine_name()` L50
- `asked()` L54 → `service_url()`
- `asked_json()` L62 → `asked()`, `SearchError`, `NoFourget`
- `web_status()` L83 → `service_url()`, `asked_json()`
- `kept()` L101
- `start()` L110 → `engine_name()`, `kept()`
- `remember()` L115 → `kept()`, `write_private()`
- `text()` L123
- `address()` L129 → `text()`
- `change()` L136 → `kept()`, `address()`, `text()`, `write_private()`, `start()`
- `plain()` L177
- `link()` L184
- `whole()` L188
- `thumb()` L192 → `link()`
- `tidy()` L196 → `link()`, `plain()`, `whole()`, `thumb()`
- `one_answer()` L219 → `asked_json()`, `tidy()`, `engine_name()`, `link()`, `plain()`, `thumb()`
- `search()` L242 → `text()`, `one_answer()`, `kept()`, `remember()`, `web_status()`, `engine_name()`, `SearchError`
- `picture()` L285 → `_public()`, `address()`, `asked()`
- `icon()` L292 → `_public()`, `asked()`
- `Reading` L298
- `.picture()` L301 → `.picture()`
- `fetched()` L306 → `_public()`, `address()`, `NewsError`, `open_outside()`
- `reading()` L329 → `fetched()`, `whole_article()`, `NewsError`, `page_text()`, `Reading`

### `app/features/widgets.py`

- `widget_catalog()` L13
- `selected_widgets()` L22 → `widget_catalog()`, `load_settings()`
- `widget_data()` L31 → `installed_apps()`, `app_status()`, `device_info()`, `backups_info()`

### `app/features/year.py`

- `top()` L33
- `months()` L37
- `time()` L43 → `spent()`, `top()`
- `heard()` L58 → `played()`, `top()`
- `spread()` L69
- `photos()` L77 → `gallery_asset_lite()`, `spread()`, `top()`, `months()`, `immich_json()`
- `places()` L105 → `between()`, `top()`
- `events()` L121 → `is_birthdays()`, `calendar_events()`, `carddav_state()`, `accounts()`, `top()`, `months()`
- `tasks()` L149 → `tasks_done()`, `months()`, `top()`
- `journal()` L162 → `numbers()`, `remembered()`
- `year()` L177 → `named_zone()`

### `app/features/year_apps.py`

- `top()` L28
- `by_month()` L32
- `ticked()` L37 → `vault_list()`, `locate()`, `vault_walk()`, `note_facts()`
- `notes()` L64 → `ticked()`, `by_month()`, `top()`
- `videos()` L74 → `jf_json()`, `jf_user()`, `top()`
- `books()` L96 → `book_names()`, `abs_conn()`, `abs_json()`, `abs_item()`, `books_state()`
- `news()` L119 → `news_on()`, `news_alone()`, `sql()`, `followed()`, `top()`, `ask()`
- `one_mailbox()` L139 → `with_box()`
- `work()` L144 → `folders_in()`, `good()`, `choose()`, `fetched()`, `listed()`
- `mail()` L167 → `accounts()`, `carddav_state()`, `top()`
- `documents()` L197 → `paperless_json()`, `by_month()`, `top()`

### `app/features/year_music.py`

- `navidrome_db()` L24
- `values()` L30
- `logged()` L39 → `navidrome_db()`, `install_setting()`, `values()`
- `listens()` L74 → `logged()`, `music_library()`, `played()`
- `year_of()` L96
- `most()` L101
- `music()` L105 → `listens()`, `year_of()`, `playlists()`, `music_dir()`, `most()`, `streak()`, `one_month()`
- `one_month()` L159 → `most()`
- `playlists()` L167 → `listed()`, `most()`

### `app/features/years.py`

- `buckets()` L32 → `immich_json()`
- `firsts()` L37 → `sections()`, `spent()`
- `events_years()` L44 → `is_birthdays()`, `calendar_state()`
- `years()` L50 → `named_zone()`, `buckets()`, `look()`, `firsts()`
- `moments()` L69
- `photos_in()` L73 → `immich_json()`, `buckets()`
- `some()` L75 → `moments()`, `immich_json()`
- `finished()` L91 → `ticked()`, `tasks_done()`, `moments()`
- `events_in()` L102 → `calendar_events()`, `is_birthdays()`
- `commits_in()` L107 → `moments()`, `committed()`, `touched()`, `yours()`
- `mood_in()` L116 → `year()`
- `of_year()` L121
- `look()` L123
- `same_day()` L159
- `grown()` L167 → `named_zone()`, `same_day()`, `years()`, `commits_in()`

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

- `Tool` L41
- `.schema()` L50
- `.listed()` L58 → `.schema()`
- `.checked()` L62 → `Failed`, `.schema()`
- `tool()` L80
- `add()` L83 → `Tool`
- `allowed()` L91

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

### `app/mcp/tools_code.py`

- `clipped()` L12
- `code_repositories()` L17 → `get()`, `short()`
- `code_read()` L24 → `get()`, `short()`, `clipped()`
- `code_commits()` L36 → `get()`, `short()`, `clipped()`
- `code_issues()` L45 → `get()`, `short()`
- `code_lately()` L53 → `get()`, `short()`, `tz()`
- `code_new_issue()` L58 → `post()`
- `code_comment()` L63 → `post()`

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
- `person()` L201 → `short()`
- `contacts_search()` L206 → `get()`, `tz()`
- `known()` L210 → `get()`, `tz()`, `short()`
- `contacts_person()` L232 → `get()`, `person()`, `short()`, `known()`, `tz()`
- `contacts_birthdays()` L248 → `get()`, `tz()`
- `contacts_add()` L259 → `Failed`, `post()`, `day()`
- `linkable()` L276 → `Failed`, `may_see()`
- `links_of()` L288 → `linkable()`, `get()`
- `end()` L300 → `get()`, `projects()`, `Failed`, `tz()`
- `links_add()` L333 → `linkable()`, `post()`, `end()`
- `links_remove()` L340 → `post()`
- `clock_alarms()` L347 → `clock_get()`, `short()`
- `clock_add_alarm()` L353 → `Failed`, `clock_get()`, `clock_set()`, `now_ms()`
- `now_ms()` L365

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

- `photos_search()` L18 → `Failed`, `post()`, `near()`, `short()`
- `photos_look()` L26 → `picture()`, `Failed`
- `library()` L35 → `get()`, `Failed`
- `music_search()` L43 → `library()`, `short()`
- `music_playlists()` L53 → `get()`, `library()`
- `music_make_playlist()` L58 → `library()`, `Failed`, `post()`, `short()`
- `film()` L68 → `short()`
- `media_going_on()` L74 → `get()`, `film()`, `short()`
- `media_search()` L93 → `get()`, `film()`, `short()`
- `can()` L112
- `home_devices()` L120 → `get()`, `Failed`, `short()`, `can()`
- `home_do()` L132 → `get()`, `Failed`, `can()`, `post()`
- `machine_status()` L145 → `get()`
- `machine_apps()` L151 → `get()`, `short()`
- `machine_notifications()` L158 → `get()`, `short()`
- `clock()` L165
- `program()` L169 → `near()`, `clock()`
- `tv_on_now()` L174 → `get()`, `program()`
- `tv_guide_search()` L184 → `get()`, `program()`
- `tv_recordings()` L189 → `get()`, `near()`, `short()`
- `tv_record()` L197 → `moment()`, `get()`, `post()`, `short()`
- `recipes_search()` L209 → `get()`, `short()`
- `recipes_read()` L215 → `get()`, `short()`
- `recipes_plan()` L221 → `day()`, `get()`, `short()`
- `recipes_plan_add()` L229 → `Failed`, `post()`
- `recipes_buy()` L236 → `get()`, `Failed`, `post()`
- `web_search()` L248 → `post()`, `short()`
- `you_time()` L257 → `get()`, `day()`
- `you_look_back()` L269 → `day()`, `parts()`
- `moment()` L274 → `near()`
- `you_places()` L280 → `get()`, `day()`, `short()`, `tz()`, `moment()`
- `you_trips()` L292 → `get()`, `tz()`, `short()`
- `you_trip_mark()` L299 → `post()`, `short()`
- `you_mood()` L308 → `day()`, `get()`, `tz()`, `short()`
- `you_year()` L316 → `parts()`
- `you_growth()` L322 → `Failed`, `day()`, `parts()`
- `parts()` L329 → `get()`, `tz()`
- `today()` L343 → `near()`, `tz()`, `moment_now()`, `day()`, `get()`, `unread()`
- `moment_now()` L357 → `now()`
- `unread()` L362 → `get()`, `tz()`, `short()`
- `search_everything()` L368 → `get()`, `tz()`, `may_see()`

### `app/mcp/tools_sync.py`

- `shown()` L13
- `outside_journal()` L17 → `journal_place()`, `seen_folders()`
- `known()` L24 → `get()`, `Failed`
- `sync_status()` L33 → `get()`, `short()`
- `sync_folder()` L41 → `get()`, `known()`, `outside_journal()`, `shown()`, `short()`
- `sync_changes()` L49 → `outside_journal()`, `get()`, `short()`, `shown()`
- `sync_conflicts()` L55 → `get()`, `journal_place()`, `locate()`, `shown()`, `short()`
- `sync_rescan()` L62 → `post()`, `known()`
- `sync_pause()` L67 → `Failed`, `post()`, `known()`

### `app/mcp/tools_torrents.py`

- `line()` L14 → `short()`
- `torrents_list()` L20 → `Failed`, `get()`, `short()`, `line()`
- `torrents_read()` L30 → `get()`, `cut()`, `short()`, `line()`
- `torrents_add()` L39 → `post()`
- `torrents_pause()` L44 → `post()`
- `torrents_resume()` L49 → `post()`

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

### `app/routes/calculator.py`

- `answered()` L11
- `keep_these()` L21 → `keep()`, `answered()`
- `clear()` L27 → `forget()`, `answered()`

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

- `places()` L12 → `car_places()`
- `set_places()` L17 → `car_places_set()`
- `synced()` L21 → `clock_get()`, `clock_set()`, `get()`, `post()`
- `read()` L23 → `clock_get()`
- `write()` L26 → `clock_set()`
- `forget_calls()` L38 → `forget()`
- `standby()` L51 → `standby_where()`

### `app/routes/code.py`

- `answered()` L12
- `status()` L27 → `gitea_status()`
- `repos()` L32 → `answered()`
- `repo()` L37 → `repository()`, `answered()`
- `look()` L43 → `look()`, `answered()`
- `picture()` L49 → `picture()`
- `commits()` L59 → `commits()`, `answered()`
- `commit()` L65 → `commit()`, `answered()`
- `releases()` L71 → `releases()`, `answered()`
- `issues()` L77 → `issues()`, `answered()`
- `issue()` L83 → `issue()`, `answered()`
- `pull_diff()` L89 → `pull_diff()`, `answered()`
- `lately()` L95 → `lately()`, `number()`, `named_zone()`, `answered()`
- `notifications()` L101 → `answered()`
- `change()` L106 → `change()`, `answered()`
- `connect()` L112 → `gitea_connect()`

### `app/routes/contacts.py`

- `address_book()` L25
- `asking()` L28
- `monica()` L42 → `contacts_status()`, `monica_error()`
- `asking()` L45 → `contacts_status()`, `monica_error()`
- `status()` L56 → `contacts_status()`
- `cards_status()` L62 → `carddav_status()`
- `cards()` L68 → `carddav_state()`, `card_public()`
- `card()` L75 → `card_detail()`
- `card_photo()` L83 → `card_by_id()`, `vcard_props()`
- `people()` L104 → `contacts_list()`
- `person()` L111 → `contact_detail()`
- `more()` L118 → `person_more()`, `monica_error()`
- `the_choices()` L132 → `choices()`
- `a_photo()` L138 → `photo()`
- `with_you()` L149 → `together()`
- `the_faces()` L166 → `people()`, `picked()`
- `face()` L181 → `pick()`
- `connect()` L191 → `contacts_connect()`
- `card_change()` L198 → `card_write()`
- `monica_change()` L214 → `contacts_write()`, `contacts_status()`, `monica_error()`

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
- `apps()` L65 → `installed_apps()`, `placed()`, `app_status()`, `read_env_file()`, `display_name()`, `load_settings()`, `search_url()`, `dock_pins()`, `app_folders()`, `admin_left()`, +5
- `app_icon_image()` L89 → `app_icon()`
- `widgets()` L98 → `selected_widgets()`, `widget_data()`
- `frame()` L103 → `installed_apps()`, `frame_answer()`
- `updates()` L112 → `image_updates()`
- `notifications()` L118 → `load_settings()`, `named_zone()`, `save_settings()`, `load_notifications()`
- `notifications_change()` L128 → `update_notifications()`

### `app/routes/iptv.py`

- `settings()` L20 → `iptv_settings()`, `connected()`
- `channels()` L25 → `iptv_channels()`, `iptv_via()`
- `answered()` L32 → `find()`
- `viniplay_status()` L50 → `viniplay_status()`
- `viniplay_connect()` L55 → `viniplay_connect()`
- `sources()` L69 → `answered()`
- `change_sources()` L75 → `answered()`
- `on_now()` L84 → `iptv_channels()`, `has_guide()`, `now_and_next()`, `answered()`
- `logo()` L91 → `iptv_channel()`, `opened()`
- `times()` L106
- `guide()` L114 → `iptv_channels()`, `answered()`
- `find()` L116 → `times()`, `iptv_channels()`, `shows()`
- `guide_search()` L123 → `iptv_channels()`, `answered()`
- `find()` L125 → `iptv_channels()`, `shows()`
- `recordings()` L137 → `iptv_channels()`, `answered()`
- `find()` L138 → `iptv_channels()`, `recordings()`
- `record()` L147 → `iptv_channel()`, `answered()`
- `find()` L149 → `iptv_channel()`, `record()`
- `recordings_change()` L160 → `change()`, `answered()`
- `recording()` L167 → `recording()`
- `via()` L183 → `iptv_sign()`, `iptv_fetch()`, `iptv_rewrite()`
- `playlists()` L237 → `iptv_save()`, `iptv_settings()`, `iptv_channels()`
- `favorite()` L253 → `iptv_settings()`, `iptv_save()`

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
- `change()` L24 → `load()`, `link_add()`, `link_remove()`, `links_unmatch()`
- `message_id()` L45 → `mail_id()`
- `mail()` L54 → `mail_where()`

### `app/routes/lookback.py`

- `asked()` L13
- `part()` L26 → `lookback()`, `asked()`
- `a_year()` L34 → `year()`, `asked()`
- `the_years()` L42 → `years()`, `asked()`
- `how_it_grew()` L48 → `grown()`, `asked()`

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

### `app/routes/mood.py`

- `answered()` L10
- `status()` L22 → `mood_status()`
- `between()` L27 → `entries()`, `trackers()`, `answered()`, `viewer()`
- `new_entry()` L33 → `add()`, `answered()`, `viewer()`
- `drop_entry()` L39 → `remove()`, `answered()`
- `change_tracker()` L44 → `tracker_change()`, `answered()`
- `connect()` L50 → `mood_connect()`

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

- `viewer()` L15 → `named_zone()`
- `everything()` L20 → `dawarich()`, `refresh()`, `places_all()`, `asked()`, `viewer()`
- `one_day()` L32 → `day()`, `asked()`, `viewer()`
- `from_to()` L38 → `whole()`, `asked()`, `viewer()`
- `one()` L45 → `place()`, `asked()`, `viewer()`
- `events()` L51 → `events_at()`, `asked()`
- `changed()` L57 → `merge()`, `links_became()`, `change()`
- `status()` L74 → `dawarich_status()`
- `map_key()` L79 → `install_setting()`
- `connect()` L85 → `dawarich_connect()`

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

### `app/routes/recipes.py`

- `answered()` L9
- `all_recipes()` L24 → `answered()`
- `status()` L29 → `recipes_status()`
- `one()` L34 → `recipe()`, `answered()`
- `photo()` L40 → `photo()`
- `plan()` L52 → `plan()`, `answered()`
- `shopping()` L58 → `answered()`
- `change()` L63 → `change()`, `answered()`
- `connect()` L69 → `recipes_connect()`

### `app/routes/search.py`

- `search()` L12 → `inside()`

### `app/routes/session.py`

- `session()` L12
- `login()` L17 → `try_password()`, `forget_failures()`, `session_id()`, `new_session()`
- `logout()` L38 → `revoke()`
- `change_password()` L46 → `try_password()`, `hash_password()`, `save_settings()`, `admin_only_for()`, `new_session()`
- `set_admin()` L66 → `try_password()`, `admin_switch()`, `close_terminals()`, `admin_left()`

### `app/routes/settings.py`

- `settings()` L29 → `read_env_file()`, `display_name()`, `search_url()`, `selected_wallpaper_id()`, `wallpaper_options()`, `load_settings()`, `birthdays_on()`, `leave_by()`, `alert_settings()`, `note_state()`, +7
- `update_settings()` L61 → `app_folders()`, `app_order()`, `widget_catalog()`, `valid_search_url()`, `valid_note_settings()`, `valid_alerts()`, `alert_settings()`, `wallpaper_path()`, `placements()`, `save_settings()`, +3
- `alert_mail()` L186 → `send_notes()`

### `app/routes/sync.py`

- `answered()` L9 → `find()`, `why()`
- `status()` L28 → `syncthing_status()`
- `everything()` L33 → `answered()`
- `folder()` L39 → `answered()`
- `find()` L41 → `folder()`, `seen_folders()`
- `changes()` L48 → `answered()`
- `conflicts()` L53 → `conflicts()`, `syncthing()`, `answered()`, `not_there()`
- `not_there()` L58
- `conflict()` L63 → `pair()`, `answered()`
- `keep()` L69 → `keep_one()`, `answered()`
- `change()` L75 → `change()`, `answered()`
- `connect()` L84 → `syncthing_connect()`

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

### `app/routes/torrents.py`

- `answered()` L12
- `status()` L33 → `status()`
- `everything()` L38 → `answered()`
- `one()` L44 → `torrent()`, `answered()`
- `place()` L50 → `place()`, `answered()`
- `add()` L56 → `add()`, `answered()`
- `change()` L62 → `change()`, `answered()`
- `again()` L68 → `again()`
- `connect()` L74 → `connect()`

### `app/routes/trips.py`

- `all_trips()` L13 → `trips()`, `asked()`, `viewer()`
- `a_trip_where()` L19 → `where()`, `viewer()`, `trip_asked()`
- `a_trip_part()` L25 → `part()`, `viewer()`, `trip_asked()`
- `a_trip_cover()` L33 → `cover()`, `viewer()`, `trip_asked()`
- `a_trip_flights()` L39 → `one()`, `flights()`, `trip_asked()`
- `find()` L41 → `one()`, `flights()`
- `trip_asked()` L47 → `one()`, `asked()`
- `trip_change()` L57 → `change()`
- `is_connected()` L68 → `airtrail_status()`
- `connect()` L73 → `airtrail_connect()`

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

### `app/routes/websearch.py`

- `answered()` L8
- `status()` L20 → `web_status()`
- `start()` L25 → `start()`
- `search()` L31 → `search()`, `answered()`
- `change()` L38 → `change()`, `answered()`
- `page()` L43 → `reading()`
- `passed()` L54
- `picture()` L66 → `picture()`, `passed()`
- `icon()` L72 → `icon()`, `passed()`

### `app/server.py`

- `Server` L53
- `main()` L60 → `cpu_usage()`, `load_settings()`, `save_settings()`, `Watcher`, `start_notes_mail()`, `start_alerts()`, `start_house()`, `Server`, `migrate_settings()`

### `app/static/ai.js`

- `aiPost()` L10
- `aiAddress()` L11
- `aiKnow()` L17
- `aiRow()` L22 → `aiPost()`, `aiKnow()`, `aiNew()`
- `aiNew()` L53 → `aiPost()`, `aiKnow()`, `aiShow()`
- `aiCopy()` L77
- `aiShow()` L84 → `aiAddress()`, `aiCopy()`

### `app/static/bigui.js`

- `bigOn()` L50
- `bigShow()` L53
- `bigBuild()` L73
- `bigNowEntry()` L91
- `bigHasSong()` L92
- `bigOpen()` L93 → `bigShow()`, `bigViewerClose()`, `bigLiveClose()`, `bigRail()`, `bigHasSong()`, `bigNowEntry()`, `bigDraw()`, `bigBuild()`
- `bigOpenPage()` L114 → `bigOpen()`, `bigOn()`, `bigPush()`
- `bigClose()` L119 → `bigHide()`, `bigViewerClose()`, `bigLiveClose()`
- `bigBack()` L131 → `bigOn()`, `bigLiveClose()`, `bigViewerClose()`, `bigDraw()`, `bigClose()`
- `bigRemember()` L143
- `bigPush()` L149 → `bigRemember()`, `bigDraw()`
- `bigRail()` L157 → `bigTick()`
- `bigTick()` L172 → `bigOn()`, `bigMini()`, `bigNowUpdate()`
- `bigDraw()` L182 → `bigHeadBack()`, `bigContent()`, `bigMini()`, `bigNowUpdate()`
- `bigContent()` L251 → `bigNowPage()`, `bigHero()`, `bigSection()`
- `bigSection()` L277 → `bigRow()`, `bigTile()`
- `bigPress()` L296 → `bigOn()`, `bigOpenPage()`, `bigPush()`
- `bigBar()` L304
- `bigArt()` L312
- `bigRow()` L316 → `bigRowButton()`
- `bigRowButton()` L324 → `bigPress()`, `bigArt()`, `bigBar()`
- `bigTile()` L332 → `bigArt()`, `bigBar()`, `bigPress()`
- `bigMini()` L340
- `bigListen()` L371 → `bigClose()`, `bigNowEntry()`, `bigNowUpdate()`, `bigOn()`, `bigBuild()`, `bigShow()`, `bigRail()`, `bigRemember()`, `bigDraw()`
- `bigNowPage()` L391 → `bigNowSeekBar()`, `bigNowFav()`
- `bigNowSeek()` L437 → `bigNowLength()`, `bigNowUpdate()`
- `bigNowSkip()` L443 → `bigNowLength()`, `bigNowUpdate()`
- `bigLyricsDraw()` L473 → `bigLyricsFollow()`
- `bigNowUpdate()` L521 → `bigLyricsLoad()`, `bigLyricsDraw()`
- `bigViewerOpen()` L583 → `bigViewerZoom()`, `bigViewerStep()`, `bigViewerPlace()`, `bigViewerShow()`
- `bigViewerStep()` L638 → `bigViewerShow()`, `bigViewerZoom()`
- `bigViewerZoom()` L648 → `bigViewerPlace()`
- `bigViewerClose()` L666
- `bigKeys()` L677 → `bigLiveBanner()`, `bigLiveStep()`, `bigLiveResume()`, `bigNowSkip()`, `bigViewerStep()`
- `bigCount()` L701
- `bigListItem()` L706 → `bigCount()`, `bigPlaylistPage()`
- `bigMusicRecent()` L723 → `bigAlbumItem()`, `bigListItem()`, `bigStationItem()`
- `bigMusicRoot()` L727 → `bigMusicReady()`, `bigCount()`, `bigHasSong()`, `bigListen()`, `bigMusicRecent()`, `bigArtistPage()`
- `bigSongs()` L747 → `bigListen()`
- `bigPlayButtons()` L757 → `bigListen()`
- `bigAlbumPage()` L762 → `bigPlayButtons()`, `bigSongs()`
- `bigPlaylistPage()` L766 → `bigCount()`, `bigPlayButtons()`, `bigSongs()`
- `bigArtistPage()` L770 → `bigCount()`, `bigListen()`, `bigSongs()`
- `bigPodsRoot()` L802 → `bigPodsReady()`, `bigPodContinue()`, `bigEpisode()`
- `bigEpisode()` L815 → `bigListen()`
- `bigPodPage()` L823 → `bigListen()`, `bigCount()`, `bigEpisode()`
- `bigVideoItem()` L842 → `bigPlayVideo()`, `bigVideoPage()`
- `bigPhoneFace()` L1029
- `bigPhoneType()` L1037
- `bigPhoneCall()` L1039 → `bigDraw()`
- `bigPhoneRoot()` L1055 → `bigPhoneCall()`, `bigPhoneFace()`, `bigPhoneType()`, `bigPhoneWhen()`, `bigPhoneNumber()`, `bigPhonePerson()`, `bigPhoneContacts()`
- `bigPhoneContacts()` L1077 → `bigPhoneType()`, `bigPhoneFace()`, `bigPhonePerson()`
- `bigPhonePerson()` L1091 → `bigPhoneFace()`, `bigPhoneCall()`, `bigPhoneType()`
- `bigPhoneNumber()` L1100 → `bigPhoneFace()`, `bigPhoneCall()`
- `bigChannelItem()` L1170 → `bigChannelArt()`, `bigLivePlay()`
- `bigLivePlay()` L1192 → `bigOn()`, `bigOpen()`, `bigLiveStep()`, `bigLiveBanner()`, `bigLiveResume()`, `bigLiveTune()`
- `bigLiveTune()` L1258 → `bigLiveFavShow()`, `bigLiveDrop()`, `bigChannelArt()`, `bigLiveBanner()`
- `bigLiveStep()` L1294 → `bigLiveTune()`
- `bigLiveBanner()` L1302
- `bigLiveClose()` L1310 → `bigLiveDrop()`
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
- `bkMenu()` L247 → `bkOpenBook()`
- `bkGrid()` L249 → `bkCover()`, `bkOpenBook()`, `bkMenu()`
- `bkHero()` L260 → `bkCover()`, `bkOpenBook()`, `bkMenu()`
- `bkCoversSoon()` L271 → `bkDrawCover()`, `bkPost()`, `bkCoverImg()`
- `bkPdfOpen()` L291
- `bkDrawCover()` L297 → `bkPdfOpen()`
- `bkOpenBook()` L320 → `bkById()`, `bkSaveNow()`, `bkCloseBook()`, `bkGet()`, `bkSmallScreen()`, `bkReaderBuild()`, `bkPdfOpen()`, `bkPdfText()`, `bkLayout()`
- `bkCloseBook()` L363 → `bkSaveNow()`, `bkLoad()`
- `bkReaderBuild()` L378 → `bkCloseBook()`, `bkContents()`, `bkSetView()`, `bkSetRtl()`, `bkFont()`, `bkCountText()`, `bkGo()`, `bkTurn()`, `bkPointer()`, `bkResizeSoon()`
- `bkSetRtl()` L419 → `bkSavePrefs()`, `bkDirMark()`, `bkShow()`
- `bkDirMark()` L430
- `bkSetView()` L443 → `bkPosExact()`, `bkPdfText()`, `bkSavePrefs()`, `bkLayout()`, `bkSaveSoon()`
- `bkFont()` L457 → `bkPosExact()`, `bkSavePrefs()`, `bkLayout()`
- `bkResizeSoon()` L470 → `bkLayout()`, `bkPosExact()`
- `bkSmallScreen()` L484
- `bkMeasureBox()` L488 → `bkSmallScreen()`
- `bkLayout()` L509 → `bkMeasureBox()`, `bkDirMark()`, `bkShow()`, `bkStart()`, `bkSections()`, `bkFlow()`
- `bkStart()` L535
- `bkSectionHtml()` L568 → `bkGet()`
- `bkFlowEl()` L577
- `bkPlace()` L584 → `bkFlowEl()`, `bkSectionHtml()`
- `bkFlow()` L601 → `bkPosSection()`, `bkPlace()`, `bkColumns()`, `bkColumnOf()`, `bkRecount()`, `bkShow()`, `bkStart()`, `bkFootUpdate()`, `bkPosNow()`
- `bkPosSection()` L650
- `bkTextNodes()` L666
- `bkColOfRect()` L677
- `bkColumnOf()` L683 → `bkPlace()`, `bkColOfRect()`, `bkTextNodes()`
- `bkOffsetOf()` L706 → `bkPlace()`, `bkTextNodes()`, `bkColOfRect()`
- `bkWhere()` L730
- `bkPosExact()` L737 → `bkWhere()`, `bkOffsetOf()`, `bkPosNow()`
- `bkPosNow()` L749 → `bkWhere()`
- `bkFace()` L766 → `bkPdfFace()`, `bkWhere()`, `bkFlowEl()`, `bkSectionHtml()`
- `bkPdfFace()` L791 → `bkPdfDraw()`
- `bkPdfDraw()` L804
- `bkShow()` L838 → `bkStart()`, `bkFace()`, `bkFootUpdate()`, `bkSaveSoon()`, `bkPdfDraw()`
- `bkFootUpdate()` L865 → `bkCountText()`
- `bkGo()` L877 → `bkStart()`, `bkShow()`, `bkTurn()`
- `bkTurn()` L889 → `bkCurlAuto()`, `bkSlideAuto()`
- `bkCurlStart()` L950 → `bkFace()`
- `bkCurlDraw()` L989 → `bkPoly()`, `bkShade()`, `bkFold()`
- `bkCurlAnimate()` L1026 → `bkCurlDraw()`
- `bkCurlAuto()` L1039 → `bkCurlStart()`, `bkCurlRetarget()`, `bkCurlDraw()`, `bkCurlAnimate()`, `bkCurlEnd()`
- `bkCurlEnd()` L1077 → `bkShow()`
- `bkSlideAuto()` L1085 → `bkFace()`, `bkShow()`
- `bkPointer()` L1106 → `bkMx()`, `bkCurlStart()`, `bkLocal()`, `bkCurlDraw()`, `bkSlideStart()`, `bkSlideMove()`, `bkTurn()`, `bkCurlAnimate()`, `bkCurlEnd()`, `bkSlideEnd()`, +1
- `bkGoTo()` L1287 → `bkGo()`, `bkPosSection()`, `bkColumnOf()`
- `bkFollow()` L1294 → `bkWhere()`, `bkGoTo()`
- `bkPdfText()` L1304 → `bkNoText()`, `bkGet()`, `bkPageText()`, `bkPost()`
- `bkSaveSoon()` L1387 → `bkPosExact()`, `bkSaveNow()`
- `bkSaveNow()` L1392 → `bkPosNow()`
- … and 20 less-connected functions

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
- `letters()` L280
- `rows()` L322
- `cuSwatch()` L334
- `cuConicPanel()` L338 → `cuPlot()`, `cuCurve()`, `cuPath()`, `cuDot()`, `cuAt()`
- `cuRecurPanel()` L361 → `cuDot()`, `cuPlot()`
- `cuStatGraph()` L387 → `cuPlot()`, `cuCurve()`, `cuDot()`, `cuNice()`
- `cuValues()` L448
- `cuList()` L449
- `cuTestsPanel()` L450 → `cuValues()`, `cuList()`
- `cuDistsPanel()` L467 → `cuValues()`
- `cuMoneyPanel()` L483 → `cuValues()`, `cuList()`
- `cuThreePanel()` L528 → `.draw()`, `cuGraphAngle()`

### `app/static/calculator/kept.js`

- `cuWaiting()` L13
- `cuOwnId()` L14
- `cuPost()` L15
- `cuKind()` L18
- `cuKindName()` L19
- `cuOwnEquals()` L22
- `cuSays()` L23 → `cuOwnEquals()`
- `cuKeep()` L26 → `cuWaiting()`, `cuOwnId()`, `cuTell()`
- `cuTell()` L35 → `cuWaiting()`, `cuPost()`
- `cuTellOld()` L51 → `cuWaiting()`, `cuOwnId()`, `cuTell()`
- `cuForget()` L63 → `cuPost()`, `cuWaiting()`
- `cuAgain()` L74

### `app/static/calculator/modes.js`

- `cuChoice()` L9
- `cuButton()` L15
- `cuTable()` L16
- `cuDecimal()` L17
- `cuKept()` L19
- `cuKeptField()` L20
- `cuPanel()` L26 → `cuStorePanel()`
- `cuNodesSaid()` L31
- `cuFormText()` L37
- `cuForm()` L40 → `cuFormText()`, `cuNodesSaid()`, `cuButton()`
- `cuAnswer()` L53
- `cuBasePanel()` L58 → `cuBaseShow()`, `cuButton()`
- `cuBaseEquals()` L63 → `cuBaseShow()`
- `cuBaseShow()` L73
- `cuPickStore()` L84 → `cuKept()`, `cuPanel()`
- `cuStorePanel()` L85 → `cuKept()`, `cuButton()`, `cuChoice()`
- `cuStatData()` L108 → `cuKept()`
- `cuStat()` L120 → `cuStatData()`
- `cuStatPanel()` L127 → `cuKept()`, `cuStatData()`, `cuDecimal()`, `cuChoice()`, `cuButton()`, `cuNodesSaid()`
- `cuDistPanel()` L166 → `cuKept()`, `cuKeptField()`, `cuChoice()`, `cuForm()`, `cuAnswer()`, `cuDecimal()`, `cuTable()`
- `cuTablePanel()` L183 → `cuKept()`, `cuKeptField()`, `cuForm()`, `cuTable()`
- `cuCoefficients()` L202 → `cuKeptField()`
- `cuPowerNames()` L206
- `cuEqnPanel()` L207 → `cuKept()`, `cuCoefficients()`, `cuPowerNames()`, `cuChoice()`, `cuForm()`, `cuAnswer()`
- `cuIneqPanel()` L236 → `cuKept()`, `cuCoefficients()`, `cuPowerNames()`, `cuChoice()`, `cuForm()`
- `cuRatioPanel()` L249 → `cuKept()`, `cuKeptField()`, `cuChoice()`, `cuForm()`, `cuAnswer()`
- `cuCell()` L264
- `cuShift()` L286
- `cuSheetPanel()` L291 → `cuKept()`, `cuCell()`, `cuDecimal()`, `cuTable()`
- `cuSheetFill()` L325 → `cuButton()`, `cuKept()`, `cuShift()`

### `app/static/calculator/window.js`

- `cuPack()` L27
- `cuSave()` L29 → `cuPack()`
- `cuLoad()` L33 → `cuUnpack()`
- `cuEnv()` L43
- `openCalculator()` L48 → `cuBuild()`, `cuDraw()`, `cuFocus()`
- `cuBuild()` L57 → `cuLoad()`, `cuPick()`, `cuDraw()`
- `cuDraw()` L77 → `cuBasic()`, `cuSci()`, `cuSave()`
- `cuFocus()` L86
- `cuPick()` L91 → `cuDraw()`, `cuFocus()`
- `cuViewMenu()` L97 → `cuMenu()`, `cuPick()`
- `cuMenu()` L98
- `cuMathNode()` L112 → `cuDress()`
- `cuMath()` L118 → `cuMathNode()`
- `cuHow()` L123
- `cuMathSaid()` L126 → `cuMath()`
- `cuShow()` L127 → `cuHow()`, `cuMathSaid()`
- `cuPlain()` L128 → `cuEnv()`, `cuHow()`
- `cuSaid()` L129
- `cuInsert()` L135 → `cuFresh()`, `cuCaret()`
- `cuFresh()` L146 → `cuFull()`
- `cuFull()` L155
- `cuCaret()` L156
- `cuClear()` L174 → `cuResult()`
- `cuMove()` L180 → `cuCaret()`
- `cuStep()` L190 → `cuResult()`
- `cuEntry()` L206 → `cuFresh()`, `cuResult()`, `cuStep()`
- `cuEquals()` L222 → `cuEnv()`, `cuResult()`, `cuSaid()`, `cuPlain()`, `cuSave()`
- `cuResult()` L249 → `cuEnv()`, `cuShow()`, `cuMath()`
- `cuResultWay()` L269 → `cuResult()`
- `cuHistoryMenu()` L281 → `cuMenu()`, `cuFocus()`, `cuResult()`
- `cuTool()` L286
- `cuBasic()` L290 → `cuTool()`, `cuEntry()`, `cuInsert()`
- `cuSign()` L304 → `cuFull()`, `cuResult()`
- `cuKeysTop()` L321 → `cuLayer()`, `cuMove()`, `cuClear()`, `cuMode()`, `cuStep()`, `cuInsert()`, `cuResultWay()`, `cuEng()`, `cuMemory()`
- `cuKeysLow()` L331 → `cuResultWay()`
- `cuKey()` L337 → `cuStoreIn()`, `cuLayer()`, `cuStoring()`, `cuInsert()`
- `cuLayer()` L350
- `cuSci()` L357 → `cuTool()`, `cuEntry()`, `cuKeysLow()`, `cuKeysTop()`, `cuStatus()`, `cuResult()`
- `cuMode()` L371 → `cuDraw()`, `cuFocus()`
- `cuStatus()` L372
- `cuSet()` L388 → `cuResult()`, `cuSave()`, `cuStatus()`
- `cuSetupMenu()` L389 → `cuSet()`, `cuMenu()`, `cuDraw()`
- `cuStoring()` L408 → `cuStatus()`
- `cuStore()` L409 → `cuEquals()`, `cuStoring()`
- `cuStoreIn()` L414 → `cuStoring()`, `cuSave()`, `cuPlain()`
- `cuRecall()` L420 → `cuInsert()`, `cuMenu()`, `cuPlain()`
- `cuMemory()` L421 → `cuEquals()`, `cuSave()`, `cuStatus()`, `cuPlain()`
- `cuEng()` L430 → `cuResultWay()`
- `cuFactors()` L431 → `cuEquals()`, `cuResultWay()`, `cuSaid()`
- `cuReset()` L436 → `cuMenu()`, `cuSet()`, `cuDraw()`, `cuFocus()`
- `cuPut()` L444 → `cuInsert()`
- `cuConstants()` L445 → `cuMenu()`, `cuPut()`
- `cuConversions()` L446 → `cuMenu()`, `cuPut()`
- `cuOptions()` L450 → `cuPut()`, `cuDraw()`, `cuMenu()`
- `cuLetters()` L468
- `cuAsk()` L469 → `cuField()`, `cuNumber()`, `cuSaid()`, `cuSave()`, `cuDraw()`, `cuFocus()`, `cuResult()`, `cuMath()`
- `cuReadEntry()` L481 → `cuResult()`, `cuSaid()`
- `cuCalcAsk()` L487 → `cuReadEntry()`, `cuLetters()`, `cuEquals()`, `cuSolveAsk()`, `cuAsk()`, `cuFull()`, `cuEnv()`, `cuShow()`
- `cuSolveAsk()` L501 → `cuReadEntry()`, `cuLetters()`, `cuAsk()`, `cuFull()`, `cuEnv()`, `cuMathSaid()`
- `cuNumber()` L526 → `cuEnv()`
- … and 9 less-connected functions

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
- `calAgenda()` L561 → `calAdd()`, `calLong()`, `calLong24()`, `calTime()`, `calEventColor()`, `calShowEvent()`, `calThatDay()`
- `calThatDay()` L584 → `calYmd()`
- `calTimeGrid()` L592 → `calRange()`, `CAL_HOUR()`, `calAdd()`, `calLong()`, `calSameDay()`, `calGo()`, `calSave()`, `calLong24()`, `calDays()`, `calLastDay()`, +11
- `calNowLine()` L718 → `calYmd()`, `CAL_HOUR()`, `calMidnight()`
- `calShowEvent()` L730 → `calEventColor()`, `calCalendar()`, `calLastDay()`, `calLong()`, `calSameDay()`, `calAdd()`, `calMidnight()`, `calTime()`, `calZone()`, `calRuleParse()`, +7
- `calPopOpen()` L798 → `calPopClose()`
- `calPopClose()` L820 → `calKeepFocus()`
- `calCanEdit()` L824
- `calMinutes()` L825
- `calWhen()` L831 → `calYmd()`
- `calFocus()` L836
- `calSend()` L838 → `calZone()`, `calLoad()`
- `calScope()` L850 → `calFocus()`
- `calEventHooks()` L868 → `calCanEdit()`, `calShowEvent()`, `calEdit()`, `calDelete()`
- `calColumnHooks()` L886 → `calCanEdit()`, `calNew()`, `calTime()`
- `calTimeDrag()` L934 → `calCanEdit()`, `calTime()`, `calShifted()`, `calDraw()`, `calCommit()`
- `calDayDrag()` L997 → `calCanEdit()`, `calFromYmd()`, `calAdd()`, `calRange()`, `calView()`, `calEventColor()`, `calYmd()`, `calDays()`, `calCommit()`, `calShifted()`
- `calCommit()` L1052 → `calScope()`, `calDraw()`, `calWhen()`, `calSend()`
- `calDelete()` L1064 → `calPopClose()`, `calScope()`, `calFocus()`, `calDraw()`, `calSend()`
- `calNew()` L1084 → `calCanEdit()`, `calMidnight()`, `calAdd()`, `calEditor()`, `calSameDay()`
- `calEdit()` L1100 → `calPopClose()`, `calEditor()`
- `calRuleSentence()` L1151 → `calWdName()`, `calList()`, `calMonthName()`, `calFromYmd()`
- `calEditor()` L1174 → `calAdd()`, `calYmd()`, `calMinutes()`, `calRuleParse()`, `calRulePreset()`, `calFromYmd()`, `calRuleSentence()`, `calWdName()`, `calMonthName()`, `calCalendar()`, +10
- … and 15 less-connected functions

### `app/static/car.js`

- `carOn()` L35
- `setCar()` L37 → `carOn()`, `carShow()`
- `carLeave()` L56 → `setCar()`
- `carBuild()` L67 → `carSeekBar()`, `carLyricsMode()`, `carFull()`, `carMusicReady()`, `carPods()`, `carNavigate()`, `carLeave()`, `carPaging()`
- `carPaging()` L115
- `carShow()` L169 → `carBuild()`, `carUpdate()`, `carPlacesLoad()`, `carNextEvent()`
- `carDuration()` L182 → `carPods()`, `carMusicReady()`
- `carClock()` L187
- `carShowAt()` L192 → `carDuration()`, `carClock()`
- `carSeekBar()` L201 → `carDuration()`, `carShowAt()`, `carPods()`, `carUpdate()`
- `carPods()` L229
- `carMusicReady()` L230
- `carToggle()` L232 → `carPods()`, `carMusicReady()`
- `carUpdate()` L243 → `carOn()`, `carNextEvent()`, `carEventShow()`, `carPods()`, `carMusicReady()`, `carLyricsLoad()`, `carShowAt()`
- `carLyricsWanted()` L293
- `carLyricsLoad()` L295 → `carLyricsWanted()`, `carMusicReady()`, `carPods()`, `carLyricsDraw()`
- `carLyricsDraw()` L314 → `carPods()`, `carLyricsFollow()`
- `carLyricsFollow()` L327 → `carLyricsWanted()`
- `carLyricsMode()` L348 → `carGlide()`, `carLyricsLoad()`
- `carGlide()` L356
- `carFull()` L371 → `carMorph()`, `carLyricsLoad()`
- `carMorph()` L390 → `carLyricsFollow()`
- `carNextEvent()` L404 → `carEventShow()`
- `carEventShow()` L411
- `carPlacesClean()` L426
- `carPlaces()` L430 → `carPlacesClean()`
- `carPlacesLoad()` L432 → `carPlaces()`, `carPlacesClean()`, `carPlacesSave()`
- `carPlacesSave()` L443 → `carPlacesClean()`
- `carGo()` L452 → `carPlaces()`, `carPlacesSave()`
- `carPlacesChange()` L464 → `carPlaces()`, `carPlacesSave()`
- `carNavigate()` L473 → `carGo()`, `carNavigateDraw()`, `carPlacesLoad()`
- `carCorner()` L489
- `carNavigateDraw()` L495 → `carPlaces()`, `carCorner()`, `carPlacesChange()`, `carGo()`
- `carNameIt()` L531 → `carPlaces()`, `carPlacesChange()`, `carNavigateDraw()`, `carCorner()`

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
- `clMap()` L242 → `clTz()`, `clCity()`, `clParts()`
- `clAddCity()` L288 → `clTz()`, `clCity()`, `clData()`, `clSave()`, `clRender()`
- `clAlarms()` L318 → `clData()`, `clAlarmTime()`, `clSave()`, `clSaysWhen()`, `clDaysText()`, `clAlarmEditor()`, `clHead()`
- `clSaysWhen()` L349 → `clNextFire()`
- `clAlarmEditor()` L357 → `clSoundPicker()`, `clData()`, `clSave()`, `clSoundStop()`, `clRender()`, `clSaysWhen()`
- `clSoundPicker()` L404 → `clSoundPlay()`, `clSoundStop()`
- `clSwElapsed()` L412
- `clStopwatch()` L414 → `clRender()`, `clData()`, `clSave()`, `clSwElapsed()`, `clDial()`, `clDuration()`
- `clDial()` L467
- `clTimerLeft()` L492
- `clTimers()` L494 → `clRender()`, `clData()`, `clHead()`, `clDuration()`, `clSave()`, `clSoundPicker()`, `clSoundStop()`, `clStartTimer()`, `clTimerLeft()`
- `clStartTimer()` L558 → `clData()`, `clSave()`, `clRender()`
- `clCheck()` L570 → `clData()`, `clSave()`, `clRender()`, `clDuration()`, `clRing()`, `clDue()`, `clAlarmTime()`
- `clDue()` L596
- `clRing()` L601 → `clData()`, `clRingEnd()`, `clSave()`, `clStartTimer()`, `clSoundPlay()`
- `clRingEnd()` L640 → `clData()`, `clSave()`, `clSoundStop()`
- `clNotes()` L658
- `clWav()` L667 → `clNotes()`
- `clPlayer()` L690
- `clUnlock()` L699 → `clPlayer()`, `clWav()`
- `clSoundPlay()` L708 → `clSoundStop()`, `clPlayer()`, `clWav()`
- `clSoundStop()` L717

### `app/static/code-issues.js`

- `gtState()` L8
- `gtLabels()` L9
- `gtOpenClose()` L11
- `gtIssueMenu()` L17 → `gtOpenClose()`
- `gtIssueLine()` L19 → `gtIssueMenu()`, `gtState()`
- `gtIssueRows()` L25 → `gtIssueLine()`, `gtNew()`
- `gtIssues()` L34 → `gtIssueRows()`
- `gtIssue()` L39 → `gtIssueMenu()`, `gtLabels()`, `gtState()`, `gtOpenClose()`
- `gtNew()` L64

### `app/static/code-repo.js`

- `gtPicture()` L8
- `gtSize()` L9
- `gtMarkdown()` L13 → `gtPicture()`
- `gtFiles()` L32 → `gtSize()`
- `gtRepo()` L41 → `gtCommits()`, `gtReleases()`, `gtTop()`
- `gtTop()` L60 → `gtFiles()`, `gtMarkdown()`
- `gtFile()` L66 → `gtFiles()`, `gtPicture()`, `gtSize()`, `gtMarkdown()`, `gtText()`, `gtLines()`
- `gtLines()` L78
- `gtText()` L79 → `gtLines()`
- `gtCommitLine()` L85
- `gtCommits()` L89 → `gtCommitLine()`
- `gtCommit()` L95 → `gtDiff()`, `gtSum()`
- `gtSum()` L100
- `gtDiffFiles()` L104
- `gtDiff()` L126 → `gtDiffFiles()`, `gtSum()`
- `gtReleases()` L142 → `gtMarkdown()`, `gtSize()`

### `app/static/code.js`

- `openCode()` L17 → `gtBuild()`, `gtLoad()`
- `closeCode()` L24
- `toggleCode()` L25
- `gtBuild()` L27
- `gtAsk()` L39
- `gtChange()` L41
- `gtButton()` L48
- `gtWeb()` L49
- `gtWhen()` L50
- `gtLong()` L51
- `gtShort()` L52
- `gtGo()` L54 → `gtLoad()`
- `gtTurn()` L55 → `gtLoad()`
- `gtBack()` L56 → `gtLoad()`
- `gtLoad()` L58 → `gtEmpty()`, `gtAsk()`, `gtButton()`
- `gtEmpty()` L75 → `gtButton()`
- `gtHead()` L83 → `gtButton()`, `gtLoad()`, `gtShort()`
- `gtMore()` L89
- `gtPaged()` L95 → `gtButton()`
- `gtStar()` L108 → `gtChange()`
- `gtRepoMenu()` L116 → `gtStar()`, `gtWeb()`
- `gtRepos()` L118 → `gtAsk()`, `gtButton()`, `gtGo()`, `gtShort()`, `gtWhen()`, `gtRepoMenu()`, `gtHead()`
- `gtDid()` L141 → `gtGo()`, `gtWhen()`
- `gtYear()` L150
- `gtLately()` L163 → `gtAsk()`, `gtHead()`, `gtPaged()`, `gtYear()`
- `gtNews()` L171 → `gtLoad()`, `gtAsk()`, `gtChange()`, `gtGo()`, `gtWhen()`, `gtButton()`, `gtHead()`
- `gtDialog()` L185 → `gtButton()`
- `gtConnect()` L200 → `gtAsk()`, `gtDialog()`, `gtLoad()`

### `app/static/contacts-faces.js`

- `cfCalled()` L6
- `cfLoad()` L8 → `cfCalled()`
- `cfShow()` L13 → `cfAvatar()`
- `cfOf()` L21 → `cfCalled()`
- `cfPick()` L27 → `cfLoad()`
- `cfFace()` L36
- `cfPicker()` L39 → `cfCalled()`
- `cfChoose()` L56 → `cfFace()`, `cfPick()`, `cfPicker()`
- `cfItems()` L61 → `cfOf()`, `cfPhotos()`, `cfChoose()`, `cfPick()`, `cfCalled()`
- `cfPhotos()` L72
- `cfAll()` L77 → `cfPhotos()`
- `cfAvatar()` L80 → `cfItems()`
- `cfForGallery()` L89 → `cfContacts()`, `cfLoad()`, `cfCalled()`, `cfOf()`, `cfPicker()`, `cfPick()`
- `cfContacts()` L103

### `app/static/contacts-more.js`

- `cmDay()` L24
- `cmFirst()` L25
- `cmEvery()` L26
- `cmSize()` L27
- `cmParts()` L32
- `cmAddButton()` L40 → `cmAddMenu()`
- `cmAddMenu()` L46 → `cmEdit()`, `cmPick()`
- `cmLoad()` L57 → `cmDraw()`
- `cmFill()` L68
- `cmDraw()` L73 → `cmFirst()`, `cmSave()`, `cmPhoto()`, `cmSize()`, `cmDay()`, `cmEdit()`, `cmRemove()`, `cmFill()`, `cmGoTo()`, `cmEvery()`
- `cmGoTo()` L135
- `cmRow()` L140 → `cmEdit()`, `cmRemove()`
- `cmTask()` L150 → `cmRow()`, `cmSave()`
- `cmPhoto()` L158
- `cmAgain()` L168 → `cmLoad()`
- `cmSend()` L175 → `cmAgain()`
- `cmSave()` L181 → `cmSend()`
- `cmRemove()` L186 → `cmAgain()`
- `cmPick()` L195 → `cmUpload()`
- `cmUpload()` L200 → `cmAgain()`
- `cmFields()` L213 → `cmFirst()`
- `cmEdit()` L236 → `cmFields()`, `cmInput()`, `cmSend()`
- `cmInput()` L267 → `cmMessages()`, `cmPeople()`
- `cmPeople()` L291
- `cmMessages()` L324 → `cmFirst()`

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
- `ctLoadList()` L100 → `ctDav()`, `ctGet()`, `ctList()`, `ctOnline()`
- `ctAvatar()` L126
- `ctList()` L138 → `ctRows()`
- `ctRows()` L144 → `ctOnline()`, `ctAvatar()`, `ctShow()`
- `ctSource()` L166 → `ctDav()`, `ctShow()`
- `ctShow()` L173 → `ctList()`
- `ctRender()` L181 → `ctShow()`, `ctConnectPage()`, `ctOnline()`, `ctCardPage()`, `ctDav()`, `ctPersonPage()`, `ctCardEdit()`, `ctEditPage()`, `ctLoadList()`, `ctRows()`
- `ctPersonPage()` L212 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`, `ctOver()`, `ctTogether()`
- `ctTogether()` L313
- `ctOver()` L353
- `ctEditPage()` L370 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`
- `ctConnectPage()` L401 → `ctDav()`, `ctPost()`, `ctLoad()`, `ctShow()`
- `ctTypeName()` L451
- `ctCardPage()` L453 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`, `ctTypeName()`, `ctOver()`, `ctTogether()`
- `ctCardEdit()` L531 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`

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
- `phForget()` L48
- `phSync()` L50 → `phData()`, `phSave()`, `phRender()`
- `phDial()` L61
- `phTail()` L63 → `phDial()`
- `phCall()` L67 → `phDial()`, `phWho()`, `phData()`, `phSave()`, `phRender()`
- `phWho()` L84 → `phTail()`
- `phPeople()` L91
- `openPhone()` L101 → `phBuild()`, `phRender()`, `phPeople()`
- `togglePhone()` L108 → `openPhone()`
- `closePhone()` L109
- `phBuild()` L111 → `phType()`, `phKeypadShow()`, `phCall()`, `phDial()`
- `phRender()` L138 → `phWho()`
- `phAvatar()` L160
- `phCallButton()` L164 → `phCall()`
- `phWhen()` L171
- `phHistory()` L179 → `phData()`, `phWhen()`
- `phMenu()` L190 → `phCall()`
- `phRow()` L193
- `phFavorites()` L201 → `phData()`, `phSave()`, `phCall()`, `phMenu()`, `phRow()`
- `phRecents()` L216 → `phData()`, `phWho()`, `phCallButton()`, `phWhen()`, `phRow()`, `phForget()`, `phMenu()`, `phSave()`
- `phContacts()` L235 → `phTail()`, `phAvatar()`, `phCall()`
- `phPerson()` L260 → `phRender()`, `phData()`, `phTail()`, `phSave()`, `phCall()`, `phCallButton()`, `phRow()`, `phAvatar()`, `phHistory()`
- `phNumber()` L286 → `phRender()`, `phData()`, `phTail()`, `phSave()`, `phAvatar()`, `phCall()`, `phCallButton()`, `phHistory()`, `phRow()`
- `phKeypad()` L307 → `phType()`, `phCall()`, `phData()`, `phKeypadShow()`
- `phType()` L337 → `phKeypadShow()`
- `phKeypadShow()` L342 → `phWho()`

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
- `docDeadlines()` L534
- `docUpload()` L550 → `docsRefreshSoon()`
- `docsRefreshSoon()` L574 → `docGet()`, `docIndexMeta()`, `docRenderSide()`, `docRender()`
- `docLocalNote()` L589 → `docShow()`
- `docLocalName()` L604
- `docLocalList()` L606 → `docLocalName()`, `docRender()`, `docSavePrefs()`, `docLocalNote()`, `docShow()`
- `docDownloadFile()` L636 → `docDownloadTo()`
- `docLocalDoc()` L643 → `docNav()`, `docShow()`, `docDownloadFile()`, `docLocalName()`, `docLocalNote()`, `docMoreButton()`, `docInfoToggle()`

### `app/static/drawer.js`

- `drawerOpen()` L9
- `toggleDrawer()` L11 → `closeDrawer()`, `drawerOpen()`, `openDrawer()`
- `openDrawer()` L16 → `renderDrawer()`
- `closeDrawer()` L30 → `drawerOpen()`
- `drawerMatches()` L38
- `builtIns()` L49
- `builtInTile()` L51 → `closeDrawer()`
- `renderLibrary()` L70 → `closeDrawer()`, `builtIns()`
- `renderDrawer()` L102 → `renderLibrary()`, `drawerMatches()`, `builtIns()`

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
- `gaSearchView()` L497 → `gaLayout()`, `gaTile()`
- `gaOpen()` L531 → `gaBuildViewer()`, `gaShowAsset()`
- `gaPhotoWindow()` L541 → `gaViewerKeys()`
- `gaBuildViewer()` L554 → `gaPlayLive()`, `gaReveal()`, `gaRenderInfo()`, `gaDownload()`, `gaStep()`, `gaFind()`, `gaMenuItems()`, `gaCloseViewer()`, `gaPhotoWindow()`
- `gaCloseViewer()` L597
- `gaNeighbor()` L608 → `gaLoadBucket()`
- `gaFind()` L632
- `gaStep()` L639 → `gaNeighbor()`, `gaShowAsset()`
- `gaShowAsset()` L646 → `gaFind()`, `gaSegments()`, `gaShowFile()`, `gaThumb()`, `gaDayLabel()`, `gaLocal()`, `gaNeighbor()`, `gaGet()`, `gaWhen()`, `gaDrawFaces()`, +1
- `gaDrawFaces()` L700
- `gaWhen()` L722
- `gaRenderInfo()` L727 → `gaCloseViewer()`, `gaShow()`, `gaWhen()`, `gaGet()`
- `gaPlayLive()` L771 → `gaFind()`
- `gaDownload()` L781 → `gaDownloadId()`
- `gaViewerKeys()` L792 → `gaCloseViewer()`, `gaStep()`, `gaRenderInfo()`
- `gaReveal()` L831 → `gaFind()`, `gaCloseViewer()`, `gaShow()`, `gaShowBucket()`
- `gaMenuItems()` L883 → `gaDownloadId()`, `gaFavorite()`, `gaArchive()`, `gaAddToAlbum()`, `gaTrash()`
- `gaChange()` L896
- `gaFavorite()` L907 → `gaChange()`, `gaGone()`
- `gaArchive()` L920 → `gaChange()`, `gaGone()`
- `gaTrash()` L926 → `gaChange()`, `gaGone()`
- `gaGone()` L934 → `gaNeighbor()`, `gaShowAsset()`, `gaCloseViewer()`, `gaDrawBucket()`
- `gaAddToAlbum()` L952 → `gaGet()`, `gaThumb()`, `gaChange()`
- `gaMapView()` L994 → `gaGet()`, `gaMercator()`
- `draw()` L1029 → `gaTileUrl()`, `gaThumb()`, `openCluster()`, `fit()`
- `openCluster()` L1112 → `fit()`, `gaThumb()`, `gaOpen()`
- `gaLocalPhotos()` L1224 → `gaLocalNote()`, `gaEstimate()`, `gaMonthLabel()`, `gaHideBucket()`, `gaShowBucket()`
- `gaShowFile()` L1258 → `gaDayLabel()`, `gaLocal()`, `gaNeighbor()`
- … and 15 less-connected functions

### `app/static/getting-started.js`

- `openAdlerosLink()` L16
- `startedLink()` L33
- `startedTick()` L34
- `startedWithout()` L37
- `startedText()` L44 → `startedLink()`, `startedTick()`, `startedWithout()`
- `openGettingStarted()` L102 → `startedText()`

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

- `el()` L60
- `svg()` L73
- `settingsFile()` L89
- `settingsThen()` L90
- `api()` L92
- `motionOK()` L103
- `fadeBackground()` L108 → `motionOK()`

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
- `serviceApp()` L14
- `storeHas()` L16
- `dockFixed()` L26
- `setDrawerHide()` L27 → `buildDock()`
- `computerName()` L32
- `nameChanged()` L37 → `buildDock()`
- `pinFor()` L45 → `appById()`
- `phoneLayout()` L49
- `bounce()` L51
- `fixedDockItem()` L61 → `bounce()`
- `builtinDockItem()` L76 → `bounce()`
- `pinnedDockItem()` L92 → `bounce()`, `builtinDockItem()`
- `dockKeyFor()` L110
- `buildDock()` L111 → `dockFixed()`, `phoneLayout()`, `dockKeyFor()`
- `isPinned()` L133
- `setPinned()` L136 → `buildDock()`
- `dockDims()` L158 → `phoneLayout()`
- `sizeDock()` L173 → `dockDims()`
- `magnify()` L184 → `phoneLayout()`, `dockDims()`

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
- `toast()` L30
- `menuOn()` L49 → `openMenu()`
- `holdStart()` L66
- `holdMove()` L73
- `holdClick()` L74
- `openMenu()` L86 → `closeMenu()`
- `closeMenu()` L111
- `opensHere()` L123
- `openApp()` L130 → `toast()`
- `newWindowItem()` L148
- `windowKind()` L150
- `openWindowFor()` L156
- `closeItem()` L161
- `menuFor()` L163 → `openWindowFor()`, `closeItem()`, `newWindowItem()`, `windowKind()`, `menuForItem()`
- `menuForItem()` L176 → `newWindowItem()`, `openApp()`, `toast()`
- `onContextMenu()` L224 → `menuFor()`, `openMenu()`
- `onPressStart()` L236 → `menuFor()`, `openMenu()`
- `onPressMove()` L249 → `closeMenu()`
- `onPressEnd()` L267
- `onPressClick()` L269
- `confirmLogout()` L276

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

- `openSearch()` L24 → `renderResults()`
- `closeSearch()` L31
- `toggleSearch()` L32 → `closeSearch()`, `openSearch()`
- `lookSoon()` L47 → `renderResults()`
- `searchFit()` L67
- `searchApps()` L76 → `searchFit()`
- `searchDay()` L83
- `searchInside()` L89 → `searchDay()`
- `searchLooks()` L107
- `renderResults()` L125 → `searchInside()`, `searchApps()`, `searchFit()`, `searchLooks()`, `select()`, `runResult()`
- `select()` L156
- `runResult()` L165 → `closeSearch()`, `webSearch()`, `openInside()`
- `openInside()` L179
- `webSearch()` L191

### `app/static/home/start.js`

- `refresh()` L6
- `startRefresh()` L39 → `stopRefresh()`, `refresh()`
- `stopRefresh()` L43
- `platformKey()` L50

### `app/static/iptv-guide.js`

- `lgTime()` L13
- `lgSpan()` L14 → `lgTime()`
- `lgSeconds()` L15
- `lgMidnight()` L17
- `lgDay()` L21 → `lgMidnight()`
- `lgOn()` L29 → `lgSeconds()`
- `lgLine()` L33 → `lgOn()`
- `lgNow()` L35
- `lgTick()` L45 → `lgNow()`, `lgLine()`, `lgSeconds()`, `lgStage()`, `lgRecordings()`
- `lgStage()` L57 → `lgOn()`, `lgSeconds()`, `lgRecordFor()`, `lgShow()`, `lgSpan()`, `lgTime()`
- `lgChannels()` L72
- `lgGuide()` L78 → `lgTime()`, `lgSpan()`, `lgShow()`, `lgDay()`, `lgCard()`, `lgHead()`, `lgMidnight()`, `lgSeconds()`, `lgChannels()`
- `lgHead()` L128
- `lgShow()` L131 → `lgSeconds()`, `lgDay()`, `lgDialog()`, `lgSpan()`, `lgRecord()`
- `lgRecordFor()` L143 → `lgDialog()`, `lgRecord()`, `lgSeconds()`
- `lgRecord()` L148 → `lgSeconds()`, `lgRecordings()`
- `lgDialog()` L156
- `lgRecordings()` L170 → `lgCard()`, `lgHead()`, `lgDay()`, `lgTime()`, `lgWatch()`
- `lgWatch()` L203
- `lgCard()` L212 → `ltConnect()`
- `ltConnect()` L218 → `lgDialog()`
- `lgConnection()` L235 → `lgCard()`

### `app/static/iptv-sources.js`

- `lsPage()` L11 → `lsDraw()`
- `lsDraw()` L29 → `lsAdd()`
- `lsAdd()` L60

### `app/static/iptv.js`

- `ltGet()` L31
- `ltPost()` L37
- `openIptv()` L46 → `ltBuild()`, `ltLoad()`
- `toggleIptv()` L51 → `openIptv()`
- `closeIptv()` L52 → `ltStop()`
- `ltBuild()` L57 → `ltRender()`
- `ltLoad()` L84 → `ltSide()`, `ltRender()`, `ltGet()`
- `ltReady()` L112 → `ltLoad()`
- `ltGroups()` L118
- `ltSide()` L124 → `ltGroups()`
- `ltShow()` L143 → `ltSide()`, `ltRender()`
- `ltVisible()` L152
- `ltRender()` L160 → `ltPlaylistsPage()`, `ltVisible()`
- `ltTile()` L181 → `ltPost()`, `ltSide()`, `ltPlay()`
- `ltHls()` L214
- `ltTune()` L232 → `ltHls()`
- `ltStage()` L258 → `ltStop()`
- `ltPlay()` L278 → `ltStage()`, `ltTune()`
- `ltStop()` L286
- `ltKeys()` L298 → `ltStop()`, `ltPlay()`
- `ltPlaylistsPage()` L312 → `ltPost()`, `ltLoad()`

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

- `keysOf()` L61
- `keyWhat()` L62
- `keyWritten()` L65
- `keyPress()` L79
- `keyShown()` L88
- `keysShown()` L89 → `keysOf()`
- `keyHint()` L91 → `keysShown()`
- `keyTitle()` L93 → `keyHint()`
- `keysSet()` L99 → `keyTitle()`
- `keyScope()` L106
- `keysSave()` L140 → `keysSet()`
- `keyRefused()` L155 → `keyShown()`
- `keyboardHelp()` L163 → `keysSave()`, `keyWritten()`, `keyRefused()`, `keysOf()`, `keyShown()`, `keysShown()`, `keyWhat()`

### `app/static/links-page.js`

- `lpKey()` L19
- `openLinks()` L21 → `lpLoad()`
- `lpTake()` L29 → `lpKey()`
- `lpLoad()` L39 → `lpDraw()`, `lpTake()`
- `lpShown()` L51
- `lpDraw()` L53 → `lpUnmatch()`, `lpSubject()`, `lpList()`, `lpSubjects()`
- `lpChips()` L73 → `lpDraw()`
- `lpHubs()` L87 → `lpKey()`
- `lpAbout()` L95 → `lpKey()`
- `lpAhead()` L102
- `lpDays()` L109
- `lpWhen()` L110 → `lpDays()`
- `lpDate()` L111
- `lpSubjects()` L113 → `lpAbout()`, `lpAhead()`, `lpDays()`, `lpHubs()`, `lpWhen()`, `lpKey()`, `lpDate()`
- `lpSubject()` L127 → `lpAbout()`, `lpAhead()`, `lpKey()`, `lpDate()`, `lpDays()`, `lpWhen()`
- `lpList()` L144 → `lpShown()`
- `lpUnmatch()` L170 → `lpLoad()`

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
- `lkTrip()` L26
- `lkPage()` L27
- `lkRepo()` L28
- `lkIssue()` L30
- `lkTorrent()` L31
- `lkPhoto()` L32
- `lkMail()` L34
- `lkGet()` L40
- `lkSend()` L46
- `lkUnlink()` L54 → `lkSend()`, `lkEnd()`
- `lkEnd()` L59
- `lkItem()` L62 → `lkDialog()`
- `lkOpen()` L65 → `lkGet()`, `lkZone()`, `lkName()`
- `lkRow()` L85 → `lkEnd()`, `lkItem()`
- `lkSection()` L100 → `lkGet()`, `lkOpen()`, `lkRow()`, `lkUnlink()`, `lkPick()`
- `lkDialog()` L121 → `lkSection()`
- `lkInside()` L145 → `lkGet()`, `lkZone()`
- `lkPick()` L148 → `lkMail()`, `lkSend()`, `lkRow()`

### `app/static/lookback.js`

- `lbAsk()` L20
- `lbDay()` L21
- `lbAt()` L23 → `lbDay()`
- `lbFill()` L67 → `lbAsk()`, `lbOfferPlaces()`
- `lbBeside()` L85 → `lbThatDay()`
- `lbThatDay()` L94 → `lbFill()`
- `lbMonday()` L108
- `lbPlus()` L109
- `openWeek()` L111 → `lbMonday()`, `lbWeek()`
- `lbWeek()` L117 → `lbPlus()`, `lbFill()`, `lbComing()`
- `lbComing()` L130 → `lbDay()`
- `lbOfferPlaces()` L151
- `lbConnect()` L159 → `lbWeek()`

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
- `mdEmbedTools()` L297 → `mdUnembed()`
- `mdEmbedBlock()` L325
- `mdUnembed()` L335 → `mdEmbedBlock()`, `mdRenderMain()`
- `mdPdfJs()` L372
- `mdPdfDrawn()` L379
- `mdPdfPages()` L382 → `mdPdfJs()`
- `mdScrollToHeading()` L476
- `mdVaultEmbed()` L486 → `mdEmbedTools()`, `mdPdfDrawn()`, `mdPdfPages()`, `mdText()`
- `mdText()` L537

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
- `mdEmbed()` L549 → `mdLink()`
- `mdHtml()` L590 → `mdHtmlNodes()`
- `mdHtmlNodes()` L595 → `mdHtmlElement()`
- `mdHtmlElement()` L615 → `mdHtmlStyle()`, `mdHtmlSrc()`
- `mdHtmlSrc()` L659
- `mdHtmlStyle()` L669
- `mdInlineHtml()` L682 → `mdHtmlElement()`, `mdInline()`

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

- `openMonth()` L15 → `moLoad()`
- `moMany()` L21
- `moStart()` L22
- `moDay()` L23
- `moLoad()` L25 → `moStart()`, `moOn()`, `moMany()`, `moGrid()`, `moOften()`, `moWeeks()`
- `moOn()` L50 → `moStart()`
- `moGrid()` L59 → `moOn()`, `moMany()`
- `moOften()` L72 → `moStart()`
- `moWeeks()` L82 → `moDay()`, `moStart()`

### `app/static/mood.js`

- `openMood()` L14 → `feBuild()`, `feLoad()`
- `closeMood()` L21
- `toggleMood()` L22
- `feBuild()` L24
- `feSend()` L34
- `feButton()` L39
- `feOf()` L40
- `feSays()` L42
- `feRange()` L51
- `feLoad()` L59 → `feRange()`
- `feHead()` L70 → `feLoad()`, `feSend()`
- `feTurn()` L81 → `feLoad()`
- `feToday()` L89 → `feLoad()`, `feHead()`, `feButton()`, `feSend()`
- `feAsk()` L111 → `feSays()`, `feButton()`
- `feEntry()` L137 → `feLoad()`, `feSend()`, `feOf()`, `feSays()`
- `feHistory()` L146 → `feHead()`, `feTurn()`
- `feMean()` L156
- `feDays()` L158 → `feMean()`
- `feBars()` L164
- `feNumbers()` L168 → `feLoad()`, `feDays()`, `feMean()`, `feBars()`, `feSays()`, `feTells()`, `feHead()`, `feTurn()`
- `feTells()` L189 → `feDays()`, `feMean()`, `feSays()`
- `feNew()` L207 → `feDialog()`, `feLoad()`
- `feConnect()` L220 → `feDialog()`, `feLoad()`
- `feDialog()` L232 → `feButton()`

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
- `nwMenu()` L281 → `nwOriginal()`, `nwRead()`, `nwStar()`
- `nwRead()` L288 → `nwRows()`, `nwSide()`, `nwDo()`, `nwTry()`
- `nwStar()` L295 → `nwRows()`, `nwDo()`, `nwTry()`
- `nwReadAll()` L300 → `nwAllFeeds()`, `nwName()`, `nwDo()`, `nwTry()`, `nwFirst()`
- `nwOriginal()` L308
- `nwOpen()` L312 → `nwRead()`, `nwRows()`, `nwReader()`
- `nwShut()` L319 → `nwReader()`, `nwRows()`
- `nwStep()` L320 → `nwOpen()`, `nwMore()`
- `nwBar()` L325 → `nwKeep()`, `nwReader()`, `nwOriginal()`, `nwStar()`, `nwStep()`, `nwRead()`
- `nwReader()` L338 → `nwWhen()`, `nwFrame()`
- `nwFrame()` L353
- `fetchPage()` L357
- `nwAddDialog()` L391 → `nwDo()`, `nwFeeds()`, `nwPick()`, `nwLoad()`, `nwPost()`
- `nwConnectPage()` L427 → `nwSide()`, `nwLoad()`, `nwPost()`, `nwTry()`, `nwPick()`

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

### `app/static/own-apps.js`

- `ownApp()` L61
- `ownWindow()` L62
- `ownToggle()` L64 → `ownWindow()`
- `ownIcon()` L70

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

- `wrMap()` L11 → `mapGrow()`
- `soonly()` L23
- `fit()` L42
- `draw()` L53 → `fit()`
- `zoom()` L83 → `draw()`
- `mapGrow()` L141
- `done()` L154
- `toggle()` L165 → `done()`

### `app/static/places.js`

- `openPlaces()` L17 → `wrBuild()`, `wrLoad()`
- `closePlaces()` L26
- `togglePlaces()` L27
- `wrBuild()` L29
- `wrAsk()` L39
- `wrFar()` L40
- `wrDate()` L41
- `wrTimes()` L42
- `wrButton()` L43
- `wrChange()` L44
- `wrLoad()` L50 → `wrEmpty()`, `wrAsk()`, `wrDraw()`
- `wrEmpty()` L63 → `wrButton()`
- `wrHead()` L71
- `wrDraw()` L80 → `wrHead()`
- `wrDot()` L87 → `wrGo()`
- `wrGo()` L88 → `wrDraw()`
- `wrDay()` L90 → `wrFar()`, `wrDate()`, `wrGo()`, `wrHead()`, `wrButton()`, `wrDot()`, `wrAsk()`
- `wrRange()` L120 → `wrDraw()`, `wrButton()`, `wrHead()`, `wrAsk()`, `wrGo()`, `wrTimes()`, `wrFar()`, `wrPhoto()`, `wrFromPhotos()`, `wrDot()`, +1
- `wrSeen()` L154 → `wrPhoto()`
- `wrFromPhotos()` L155
- `wrPhoto()` L156
- `wrPlaces()` L164 → `wrDraw()`, `wrAsk()`, `wrDate()`, `wrGo()`, `wrMenu()`, `wrTimes()`, `wrHead()`, `wrDot()`
- `wrMenu()` L178 → `wrMerge()`, `wrChange()`
- `wrPlace()` L181 → `wrDraw()`, `wrAsk()`, `wrChange()`, `wrButton()`, `wrMenu()`, `wrDate()`, `wrTimes()`, `wrHead()`, `wrDot()`, `wrBars()`
- `wrBars()` L215
- `wrMerge()` L221 → `wrChange()`, `wrFar()`, `wrTimes()`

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

### `app/static/recipes.js`

- `openRecipes()` L15 → `rpBuild()`, `rpLoad()`
- `closeRecipes()` L21 → `rpSleep()`
- `toggleRecipes()` L22
- `rpBuild()` L24
- `rpAsk()` L34
- `rpChange()` L35
- `rpButton()` L40
- `rpLoad()` L42 → `rpEmpty()`, `rpAsk()`, `rpDraw()`
- `rpDraw()` L53 → `rpSleep()`
- `rpGo()` L58 → `rpLoad()`
- `rpEmpty()` L60 → `rpButton()`
- `rpHead()` L67 → `rpLoad()`
- `rpPhoto()` L74
- `rpList()` L76 → `rpPhoto()`, `rpGo()`, `rpChange()`, `rpPlan()`, `rpButton()`, `rpHead()`
- `rpImport()` L95 → `rpGo()`, `rpDialog()`
- `rpAmount()` L108
- `rpSays()` L115 → `rpAmount()`
- `rpTimed()` L118 → `rpButton()`
- `rpRecipe()` L130 → `rpAsk()`, `rpButton()`, `rpSays()`, `rpChange()`, `rpLoad()`, `rpBuy()`, `rpPlan()`, `rpPhoto()`, `rpTimed()`
- `rpCook()` L153 → `rpButton()`, `rpRecipe()`, `rpSleep()`, `rpTimed()`, `rpSays()`
- `rpSleep()` L174
- `rpWeek()` L178 → `rpDraw()`, `rpAsk()`, `rpHead()`, `rpChange()`, `rpGo()`, `rpPlan()`, `rpButton()`
- `rpPlan()` L193 → `rpDialog()`, `rpChange()`, `rpDraw()`
- `rpShopping()` L207 → `rpDraw()`, `rpAsk()`, `rpChange()`, `rpDialog()`, `rpButton()`, `rpHead()`
- `rpBuy()` L227 → `rpChange()`, `rpAsk()`
- `rpConnect()` L238 → `rpDialog()`, `rpLoad()`
- `rpDialog()` L249 → `rpButton()`

### `app/static/settings.js`

- `saveAlerts()` L68
- `alertsRow()` L74 → `saveAlerts()`
- `alertsMail()` L93 → `saveAlerts()`
- `connectionAsk()` L194 → `connectionState()`
- `connectionChip()` L199 → `connectionAsk()`
- `connectionRow()` L206 → `closeSettings()`, `connectionChip()`, `connectionAsk()`
- `icon()` L238
- `lookup()` L266
- `openSettings()` L282 → `loadCatalog()`, `loadSettings()`, `refreshLive()`, `renderNav()`, `settingsPlace()`, `settingsGo()`
- `closeSettings()` L302
- `loadSettings()` L328 → `closeSettings()`, `renderSide()`
- `refreshLive()` L347 → `loadSettings()`
- `previewTv()` L378 → `icon()`
- `previewCar()` L385 → `icon()`
- `renderSide()` L392 → `icon()`, `previewDesktop()`, `previewTv()`, `previewCar()`, `navOwner()`, `duration()`
- `forMode()` L462
- `categoryLabel()` L470
- `pageOf()` L474
- `pageRows()` L475 → `forMode()`
- `subOf()` L477
- `subPage()` L478 → `subOf()`
- `settingsWhere()` L483 → `pageOf()`, `categoryLabel()`, `subPage()`
- `settingsPlace()` L490 → `forMode()`, `subOf()`, `pageOf()`
- `settingsGo()` L506 → `settingsNarrow()`, `renderRows()`
- `renderNav()` L546 → `pageRows()`, `pageIcon()`, `categoryLabel()`, `settingsGo()`, `navOwner()`
- `pageIcon()` L561 → `icon()`
- `navOwner()` L564 → `icon()`
- `renderRows()` L583 → `pageOf()`, `subPage()`, `categoryLabel()`, `pageNodes()`, `searchNodes()`, `updateApplyBar()`
- `pageNodes()` L609 → `pageRows()`, `subOf()`, `buildRow()`, `subLink()`, `subPage()`, `connectionHow()`
- `linkRow()` L624 → `icon()`, `settingsGo()`
- `subLink()` L631 → `connectionChip()`, `lookup()`, `icon()`, `linkRow()`
- `saysAll()` L644
- `matches()` L645 → `forMode()`, `saysAll()`
- `searchNodes()` L648 → `pageRows()`, `categoryLabel()`, `saysAll()`, `linkRow()`, `pageIcon()`, `matches()`, `settingsWhere()`, `pageOf()`, `settingsGo()`, `buildRow()`, +3
- `adminNote()` L672
- `buildRow()` L678 → `renderSide()`, `wallpaperPicker()`, `configInput()`, `adminSwitch()`, `alertsRow()`, `alertsMail()`, `adminNote()`, `connectionRow()`, `maintSetupRow()`, `maintTaskRow()`, +3
- `wallpaperPicker()` L841 → `renderSide()`
- `configInput()` L864 → `updateApplyBar()`
- `configRows()` L891
- `updateApplyBar()` L895 → `configRows()`
- `applyPending()` L906 → `configRows()`, `confirmDialog()`, `startAction()`, `renderRows()`
- `maintLoad()` L948
- `maintSetupRow()` L963 → `adminNote()`, `maintLoad()`
- `maintTaskRow()` L989 → `adminNote()`, `maintLoad()`, `maintWhen()`, `maintScheduleText()`, `maintWhenThere()`, `maintScheduleDialog()`, `maintLogs()`, `maintRun()`
- `ordinal()` L1028
- `maintScheduleText()` L1032 → `ordinal()`
- `maintScheduleDialog()` L1048 → `ordinal()`, `confirmDialog()`, `maintScheduleText()`, `renderRows()`, `openModal()`
- `maintRun()` L1116 → `confirmDialog()`, `maintLoad()`, `renderRows()`, `startAction()`
- `maintLogs()` L1128 → `maintLoad()`, `openModal()`
- `runAction()` L1152 → `confirmDialog()`, `startAction()`
- `startAction()` L1162 → `jobDialog()`
- `adminSwitch()` L1180 → `adminDialog()`, `setAdmin()`
- `setAdmin()` L1187 → `showAdmin()`, `armAdmin()`
- `showAdmin()` L1204 → `renderNav()`, `renderRows()`, `renderSide()`
- `armAdmin()` L1225 → `noteAdmin()`
- `noteAdmin()` L1229 → `showAdmin()`
- `adminDialog()` L1237 → `setAdmin()`, `openModal()`
- `openModal()` L1268 → `closeModal()`
- `confirmDialog()` L1289 → `closeModal()`, `openModal()`
- `jobDialog()` L1345 → `waitForRestart()`, `loadSettings()`, `openModal()`
- … and 18 less-connected functions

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
- `siteCard()` L314 → `storeMenu()`, `siteOpenIn()`, `addressDialog()`, `appAction()`, `button()`
- `siteOpenIn()` L329
- `addressDialog()` L340 → `actionDone()`, `renderStore()`
- `siteDialog()` L380 → `postAction()`, `waitForJob()`, `renderStore()`
- `storeMenu()` L436
- `storeCard()` L438 → `renderStore()`, `siteCard()`, `hasUpdate()`, `button()`, `appAction()`, `logsDialog()`, `addressDialog()`, `storeMenu()`
- `logsDialog()` L505 → `postAction()`, `waitForJob()`
- `availableCard()` L536 → `button()`, `appAction()`, `storeMenu()`
- `startImport()` L578 → `renderStore()`
- `leaveImport()` L585 → `renderStore()`
- `titleCase()` L590
- `freeServices()` L594
- `webPort()` L598
- `appDefaults()` L603 → `webPort()`, `titleCase()`
- `guessOwner()` L615
- `reassignOwners()` L630 → `freeServices()`, `guessOwner()`
- `defaultAnswer()` L640 → `freeServices()`, `appDefaults()`, `reassignOwners()`
- `scanFolder()` L649 → `renderStore()`, `postAction()`, `waitForJob()`
- `renderImport()` L680
- `importHead()` L685
- `actionsRow()` L689
- `importPathStep()` L693 → `scanFolder()`, `importHead()`, `actionsRow()`, `button()`
- `importPickStep()` L708 → `renderStore()`, `button()`, `defaultAnswer()`, `importHead()`, `actionsRow()`
- `plannedApps()` L739 → `freeServices()`
- `importFileStep()` L749 → `appDefaults()`, `reassignOwners()`, `renderStore()`, `plannedApps()`, `button()`, `runImports()`, `actionsRow()`
- `plannedAll()` L856 → `plannedApps()`
- `runImports()` L860 → `plannedAll()`, `renderStore()`, `webPort()`, `postAction()`, `waitForJob()`, `checkApps()`
- `importRunStep()` L893 → `plannedAll()`, `importHead()`, `actionsRow()`, `button()`

### `app/static/sync-conflicts.js`

- `syFolderOf()` L8
- `syConflicts()` L10 → `syFolderOf()`
- `syConflict()` L23 → `syFolderOf()`, `syKeep()`, `syBeside()`
- `syBeside()` L33 → `syLines()`, `sySame()`
- `syLines()` L40
- `sySame()` L41
- `syKeep()` L49 → `syKeepInRoot()`
- `syKeepInRoot()` L59

### `app/static/sync-folder.js`

- `syOpenIn()` L11
- `syFolderMenu()` L12 → `syIgnores()`, `sySet()`, `syShareWith()`, `syRemoveFolder()`
- `syRemoveFolder()` L18 → `syLeave()`
- `syDeviceMenu()` L22 → `syRemoveDevice()`, `syShareTo()`
- `syRemoveDevice()` L26 → `syLeave()`
- `syLeave()` L31
- `syFolder()` L35 → `syUnshare()`, `syFolderMenu()`, `syOpenIn()`, `syThrow()`, `syShareWith()`, `syIgnores()`, `sySet()`
- `syThrow()` L56
- `syUnshare()` L63
- `syDevice()` L69 → `syUnshare()`, `syDeviceMenu()`, `syShareTo()`
- `syField()` L81
- `syPick()` L82
- `syLabel()` L83
- `syAdd()` L86 → `syField()`, `syLabel()`
- `syAccept()` L96 → `syField()`, `syLabel()`
- `syShareWith()` L107 → `syPick()`
- `syShareTo()` L113 → `syPick()`
- `sySet()` L120 → `syField()`, `syPick()`, `syLabel()`
- `syIgnores()` L144

### `app/static/sync.js`

- `openSync()` L16 → `syBuild()`, `syLoad()`
- `closeSync()` L25
- `toggleSync()` L26
- `syBuild()` L28
- `syAsk()` L40
- `syPost()` L42
- `syDo()` L49 → `syPost()`, `syLoad()`
- `syGo()` L56 → `syLoad()`
- `syBack()` L57 → `syLoad()`
- `sySoon()` L60 → `syLoad()`
- `syLoad()` L67 → `syAsk()`, `sySpeeds()`, `sySpeed()`
- `syEmpty()` L101 → `syLoad()`
- `syHead()` L108 → `syLoad()`
- `syMore()` L114
- `sySay()` L122
- `syChip()` L123 → `sySay()`
- `syPercent()` L124
- `syBar()` L125
- `syShare()` L126
- `syNeeds()` L127
- `sySpeeds()` L130
- `sySpeed()` L139
- `syAsking()` L146 → `syIgnoreDevice()`, `syIgnoreFolder()`
- `syIgnoreDevice()` L153 → `syDo()`
- `syIgnoreFolder()` L156 → `syDo()`
- `syAllMenu()` L161 → `syDo()`
- `syTop()` L169 → `syDo()`, `syHead()`, `syMore()`
- `syFolders()` L174 → `syGo()`, `syChip()`, `syBar()`, `syShare()`, `syNeeds()`, `syAsking()`, `syTop()`
- `syDevices()` L188 → `syGo()`, `syPercent()`, `sySpeed()`, `syAsking()`, `syTop()`
- `syChanges()` L201 → `syAsk()`, `syGo()`, `syHead()`
- `syConnect()` L210 → `syAsk()`, `syPost()`, `syLoad()`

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
- `tkBoard()` L411 → `tkRenameBucket()`, `tkBucketMenu()`, `tkCard()`, `tkAddRow()`, `tkDropColumn()`, `tkDragColumn()`, `tkNewBucket()`
- `tkDragColumn()` L443 → `tkSend()`, `tkShow()`
- `tkCard()` L465 → `tkDue()`, `tkLabel()`, `tkLabelChip()`, `tkColor()`, `tkOpen()`, `tkTaskMenu()`, `tkRender()`, `tkBoardCounts()`
- `tkBoardCounts()` L490
- `tkDropColumn()` L499 → `tkBoardCounts()`, `tkSend()`, `tkShow()`
- `tkDropOnProject()` L534 → `tkSend()`, `tkProject()`, `tkShow()`
- `tkTaskMenu()` L549 → `tkOpen()`, `tkToggleDone()`, `tkEndOf()`, `tkPatch()`, `tkDelete()`
- `tkEndOf()` L561
- `tkPatch()` L563 → `tkSend()`, `tkOpen()`, `tkShow()`
- `tkDelete()` L569 → `tkFocus()`, `tkClose()`, `tkSend()`, `tkShow()`
- `tkProjectMenu()` L578 → `tkSetMode()`, `tkShow()`, `tkRenameProject()`, `tkDeleteProject()`
- `tkBucketMenu()` L588 → `tkRenameBucket()`, `tkFocus()`, `tkSend()`, `tkShow()`
- `tkAsk()` L599 → `tkFocus()`
- `tkNewProject()` L605 → `tkAsk()`, `tkSend()`, `tkLoadMeta()`, `tkShow()`
- `tkRenameProject()` L614 → `tkAsk()`, `tkLoadMeta()`, `tkRender()`, `tkSend()`
- `tkDeleteProject()` L619 → `tkFocus()`, `tkSend()`, `tkLoadMeta()`, `tkShow()`
- `tkNewBucket()` L627 → `tkAsk()`, `tkSend()`, `tkShow()`
- `tkRenameBucket()` L632 → `tkAsk()`, `tkSend()`, `tkShow()`
- `tkClose()` L639 → `tkMarkSelected()`, `tkFocus()`
- `tkMarkSelected()` L647
- `tkOpen()` L653 → `tkSend()`, `tkShow()`, `tkToggleDone()`, `tkYmd()`, `tkKeepFocus()`, `tkColor()`, `tkAsk()`, `tkDelete()`, `tkMarkSelected()`
- `tkKeepFocus()` L769
- `tkFocus()` L775
- `tkKeys()` L780 → `tkClose()`, `tkToggleDone()`, `tkOpen()`, `tkDelete()`, `tkSetMode()`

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
- `wireTerminal()` L971 → `keySequence()`, `termModsUsed()`, `termPastePictures()`, `termPaste()`, `termMouse()`, `newTerminalWindow()`, `termCell()`, `termMouseReport()`, `resizeTerminal()`, `termKeysBar()`, +3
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

- `ytFront()` L21
- `ytPlaying()` L31
- `ytTick()` L46 → `ytPlaying()`, `ytFront()`, `ytLimit()`, `ytTell()`
- `ytBeat()` L72
- `ytTell()` L85 → `ytBeat()`, `ytKnow()`
- `ytKnow()` L95
- `ytStart()` L107 → `ytKnow()`
- `ytDay()` L117
- `ytLimit()` L118 → `ytDay()`, `ytStop()`, `ytName()`
- `ytStop()` L131 → `ytDay()`, `ytLong()`, `ytName()`
- `openTime()` L147 → `ytMidnight()`, `ytTell()`
- `ytName()` L153
- `ytLong()` L154
- `ytIcon()` L155
- `ytMidnight()` L157
- `ytSay()` L158
- `ytSpans()` L159 → `ytSay()`
- `ytLoad()` L170 → `ytDay()`
- `ytSum()` L181
- `ytCounted()` L183 → `ytDay()`, `ytMidnight()`
- `ytApps()` L185
- `ytDraw()` L191 → `ytCounted()`, `ytDay()`, `ytLoad()`, `ytSum()`, `ytMidnight()`, `ytLong()`, `ytButton()`, `ytBars()`, `ytSay()`, `ytApps()`, +4
- `ytLines()` L225 → `openTime()`, `ytIcon()`, `ytLong()`, `ytName()`
- `ytWhere()` L228 → `ytLong()`
- `ytButton()` L236
- `ytBars()` L240
- `ytTip()` L251 → `ytButton()`, `ytLimitMenu()`, `ytName()`, `ytLong()`
- `ytLimitMenu()` L259 → `ytStart()`, `ytLong()`, `ytName()`
- `ytSwitch()` L272 → `ytLoad()`
- `ytForget()` L278 → `ytLoad()`

### `app/static/today.js`

- `tdOn()` L29
- `openToday()` L31 → `tdTab()`, `tdLoad()`
- `toggleToday()` L35 → `openToday()`
- `closeToday()` L36
- `tdTab()` L39 → `tdBuild()`
- `tdBuild()` L52 → `tdLoad()`, `tdOn()`
- `tdZone()` L82
- `tdYmd()` L83
- `tdTime()` L84
- `tdDays()` L85
- `tdCount()` L86
- `tdGet()` L89
- `tdMenu()` L100
- `tdLine()` L101 → `tdMenu()`
- `tdSame()` L108
- `tdTimes()` L115 → `tdTime()`, `tdYmd()`
- `tdEvents()` L124 → `tdLine()`, `tdSame()`, `tdTimes()`
- `tdTile()` L130 → `tdMenu()`
- `tdSay()` L136
- `tdDone()` L139 → `tdGet()`, `tdYmd()`, `tdZone()`, `tdSay()`
- `tdUntil()` L147
- `tdAgo()` L267 → `tdTime()`, `tdYmd()`
- `tdTask()` L274 → `tdYmd()`, `tdLine()`, `tdTime()`
- `tdVideos()` L288
- `tdPodcasts()` L292
- `tdBooks()` L300
- `tdHead()` L308
- `tdLoad()` L314 → `tdHead()`, `tdYmd()`, `tdSay()`, `tdShow()`
- `tdShow()` L334

### `app/static/torrents-one.js`

- `qbTurn()` L11
- `qbMenu()` L12 → `qbShow()`, `qbTurn()`, `qbNew()`, `qbDelete()`, `qbLimits()`
- `qbShow()` L22
- `qbNew()` L30
- `qbLimits()` L35
- `qbDelete()` L43
- `qbDay()` L62
- `qbFacts()` L63 → `qbDay()`
- `qbOne()` L70 → `qbFacts()`, `qbShow()`, `qbTurn()`, `qbMenu()`

### `app/static/torrents.js`

- `openTorrents()` L17 → `qbBuild()`, `qbLoad()`
- `closeTorrents()` L23
- `toggleTorrents()` L24
- `qbBuild()` L26 → `qbAdd()`, `qbTick()`
- `qbPost()` L50
- `qbChange()` L54 → `qbPost()`, `qbTick()`
- `qbGo()` L65 → `qbLoad()`
- `qbSpeed()` L66
- `qbLeft()` L67
- `qbTick()` L70 → `qbAsk()`, `qbLoad()`
- `qbAsk()` L82
- `qbLoad()` L84 → `qbTop()`, `qbAsk()`, `qbList()`
- `qbTop()` L108
- `qbEmpty()` L110 → `qbLoad()`, `qbPost()`, `qbTop()`
- `qbSays()` L123 → `qbLeft()`
- `qbRates()` L127 → `qbSpeed()`
- `qbBar()` L128
- `qbRow()` L132 → `qbBar()`, `qbGo()`, `qbRates()`, `qbSays()`
- `qbSorted()` L146
- `qbList()` L147 → `qbSorted()`, `qbRow()`, `qbGroups()`, `qbChange()`, `qbSpeed()`, `qbAdd()`, `qbTop()`
- `qbGroups()` L191 → `qbChange()`
- `qbMore()` L208 → `qbChange()`, `qbLoad()`, `qbPost()`
- `qbField()` L217
- `qbInput()` L218
- `qbLimit()` L220 → `qbInput()`
- `qbLimitOf()` L221
- `qbNames()` L222
- `qbSpeedDialog()` L224 → `qbLimit()`, `qbChange()`, `qbField()`, `qbLimitOf()`
- `qbPlaceDialog()` L230 → `qbInput()`, `qbChange()`
- `qbRead()` L239
- `qbAdd()` L241 → `qbInput()`, `qbField()`, `qbNames()`, `qbPost()`, `qbRead()`, `qbTick()`
- `qbConnect()` L273 → `qbInput()`, `qbPost()`, `qbLoad()`

### `app/static/trips.js`

- `openTrips()` L19 → `tpBuild()`, `tpLoad()`, `tpEdit()`
- `closeTrips()` L26
- `toggleTrips()` L27
- `tpBuild()` L29
- `tpAsk()` L39
- `tpChange()` L40
- `tpButton()` L45
- `tpDay()` L46
- `tpLong()` L47
- `tpDates()` L48 → `tpDay()`
- `tpWhen()` L53 → `tpLong()`
- `tpLoad()` L58 → `tpAsk()`, `tpDraw()`
- `tpDraw()` L68 → `tpTrip()`, `tpList()`
- `tpGo()` L74 → `tpDraw()`
- `tpMenu()` L78 → `tpEdit()`, `tpChange()`, `tpLoad()`
- `tpCard()` L88 → `tpDates()`, `tpWhen()`, `tpLong()`, `tpGo()`, `tpAsk()`, `tpMenu()`
- `tpList()` L96 → `tpDates()`, `tpButton()`, `tpEdit()`, `tpChange()`, `tpLoad()`, `tpLong()`
- `tpEdit()` L116 → `tpChange()`, `tpLoad()`
- `tpTrip()` L143 → `tpLong()`, `tpButton()`, `tpDates()`, `tpMenu()`, `tpWhen()`, `tpOwn()`, `tpAsk()`, `tpFlights()`, `tpDays()`, `tpDay()`, +1
- `tpOwn()` L185 → `tpChange()`
- `tpFlights()` L204 → `tpDay()`
- `tpDays()` L209 → `tpLong()`, `tpButton()`, `tpDay()`, `tpWhere()`
- `tpWhere()` L230
- `tpConnect()` L243 → `tpButton()`

### `app/static/tv.js`

- `tvOn()` L80
- `setTv()` L82 → `tvOn()`, `tvShow()`, `tvControlCenterClose()`
- `tvBuild()` L98 → `tvControlCenterClose()`, `tvOn()`, `tvTiles()`
- `tvShow()` L124 → `tvBuild()`, `tvTiles()`, `tvFeed()`
- `tvColumns()` L144
- `tvAppList()` L147
- `tvTiles()` L151 → `tvAppList()`, `tvColumns()`
- `tvIcon()` L167
- `tvTile()` L177 → `tvIcon()`, `tvFocusSoon()`, `tvFocused()`, `tvTiltReset()`, `tvTilt()`
- `tvFocused()` L195 → `tvScrollTo()`, `tvShelf()`
- `tvScrollTo()` L207
- `tvScrolled()` L214
- `tvTilt()` L219
- `tvTiltReset()` L228
- `tvNudge()` L231
- `tvFeedItems()` L244
- `tvFeed()` L256 → `tvFeedItems()`, `tvHoverFocus()`
- `tvHoverFocus()` L282
- `tvVideoList()` L288
- `tvBackdrop()` L310
- `tvHead()` L329
- `tvCard()` L334
- `tvShelf()` L342 → `tvBackdrop()`, `tvHead()`, `tvVideosShelf()`, `tvFeedShelf()`, `tvCard()`
- `tvFeedShelf()` L379 → `tvFeedItems()`, `tvBackdrop()`, `tvHoverFocus()`, `tvHead()`
- `tvVideosShelf()` L394 → `tvVideoList()`, `tvBackdrop()`, `tvHead()`, `tvCard()`, `tvFocusSoon()`
- `tvControlCenter()` L417 → `tvControlCenterClose()`, `tvFocusSoon()`
- `tvControlCenterClose()` L457
- `tvScope()` L472
- `tvShown()` L485
- `tvFocusFirst()` L493 → `tvScrollTo()`
- `tvFocusLost()` L509 → `tvScope()`, `tvShown()`
- `tvFocusSoon()` L522 → `tvOn()`, `tvScope()`, `tvFocusFirst()`, `tvFocusLost()`
- `tvMove()` L536 → `tvScope()`, `tvShown()`, `tvNudge()`
- `tvBack()` L562 → `tvControlCenterClose()`, `tvFocusSoon()`, `tvFocusFirst()`, `tvFocusLost()`, `tvScrollTo()`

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
- `vmPlay()` L197
- `vmPlaying()` L201
- `vmTime()` L209 → `vmAll()`, `vmClock()`, `vmWaveDraw()`
- `vmPeaks()` L220
- `vmWave()` L226 → `vmUrl()`, `vmPeaks()`, `vmKeyOf()`, `vmLength()`, `vmWaveDraw()`
- `vmBars()` L239
- `vmWaveDraw()` L252 → `vmAll()`, `vmBars()`
- `vmRecorder()` L261
- `vmElapsed()` L285
- `vmName()` L286
- `vmStart()` L288 → `vmRecorder()`, `vmName()`, `vmDone()`, `vmClock()`, `vmElapsed()`, `vmBars()`
- `vmStop()` L331
- `vmDone()` L335 → `vmElapsed()`, `vmRecorder()`, `vmKeep()`
- `vmKeep()` L350 → `vmDraw()`, `vmPost()`, `vmFailed()`, `vmSave()`, `vmLoad()`
- `vmUnsavedRow()` L365 → `vmKeep()`, `vmDownload()`, `vmClock()`, `vmTitle()`

### `app/static/web.js`

- `openWeb()` L15 → `wbBuild()`, `wbRead()`, `wbSearch()`, `wbGo()`, `wbDraw()`
- `closeWeb()` L24
- `toggleWeb()` L25
- `wbEl()` L28
- `wbHost()` L29
- `wbPicture()` L30
- `wbButton()` L31
- `wbIcon()` L32
- `wbTab()` L33
- `wbBuild()` L35 → `wbAsked()`, `wbGo()`, `wbIcon()`
- `wbKey()` L51 → `wbStar()`, `wbStep()`, `wbTab()`, `wbTurn()`
- `wbStep()` L60
- `wbGo()` L67 → `wbDraw()`
- `wbMove()` L73 → `wbDraw()`
- `wbBack()` L80 → `wbMove()`
- `wbForward()` L81 → `wbMove()`
- `wbDraw()` L83
- `wbChange()` L92 → `wbKept()`
- `wbKept()` L99
- `wbAsked()` L105 → `wbRead()`, `wbSearch()`
- `wbStart()` L115 → `wbDraw()`, `wbButton()`, `wbAgain()`, `wbChange()`
- `wbAgain()` L135 → `wbDraw()`
- `wbForget()` L136 → `wbAgain()`, `wbChange()`
- `wbFavourite()` L139 → `wbHost()`, `wbPress()`, `wbRead()`, `wbAgain()`, `wbChange()`, `wbItems()`
- `wbRecent()` L147 → `wbSearch()`, `wbAgain()`, `wbChange()`
- `wbPress()` L154
- `wbStarred()` L162
- `wbStar()` L163 → `wbChange()`, `wbHost()`, `wbStarDrawn()`
- `wbStarDrawn()` L170 → `wbAgain()`, `wbStarred()`
- `wbItems()` L176 → `wbRead()`, `wbTab()`, `wbStar()`, `wbStarred()`
- `wbSearch()` L181 → `wbGo()`, `wbFind()`
- `wbPost()` L185
- `wbFind()` L191 → `wbDraw()`, `wbKept()`, `wbPost()`
- `wbMore()` L202 → `wbPost()`, `wbDraw()`
- `wbEngines()` L218 → `wbChange()`, `wbFind()`
- `wbResults()` L224 → `wbSearch()`, `wbButton()`, `wbEngines()`, `wbFailed()`, `wbMore()`, `wbRecentless()`
- `wbRecentless()` L238 → `wbSearch()`
- `wbFailed()` L239 → `wbButton()`, `wbFind()`
- `wbWhen()` L244
- `wbLong()` L245
- `wbImg()` L247 → `wbPicture()`
- `wbAnswer()` L253 → `wbEl()`, `wbImg()`, `wbHost()`, `wbPress()`, `wbRead()`
- `wbHit()` L257 → `wbEl()`, `wbPress()`, `wbRead()`, `wbItems()`, `wbHost()`, `wbImg()`, `wbWhen()`
- `wbVideo()` L262 → `wbEl()`, `wbImg()`, `wbLong()`, `wbPress()`, `wbTab()`, `wbHost()`, `wbItems()`, `wbWhen()`
- `wbImage()` L266 → `wbImg()`, `wbGo()`, `wbPictureItems()`
- `wbPictureItems()` L274 → `wbItems()`, `wbTab()`
- `wbTurn()` L278 → `wbDraw()`
- `wbShow()` L282 → `wbPicture()`, `wbIcon()`, `wbTurn()`, `wbPictureItems()`, `wbHost()`, `wbButton()`, `wbTab()`
- `wbRead()` L296 → `wbGo()`, `wbStarDrawn()`
- `wbPage()` L300 → `wbHost()`, `wbButton()`, `wbStar()`, `wbTab()`, `wbStarDrawn()`
- `arrived()` L318 → `wbButton()`, `wbSearch()`, `wbRead()`

### `app/static/welcome-apps.js`

- `welcomeOpenButton()` L47
- `phoneSteps()` L151
- `welcomeLinks()` L170
- `layeredState()` L194
- `welcomeChip()` L209 → `welcomeLinks()`, `layeredState()`
- `welcomeHow()` L220 → `welcomeMapKey()`, `welcomeOpenButton()`
- `welcomeMapKey()` L306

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
- `welcomeButton()` L300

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

### `app/static/year-counted.js`

- `yrClock()` L9
- `yrTimes()` L10
- `yrSumsSaid()` L15 → `yrTimes()`, `yrClock()`
- `yrCalculatorCards()` L29 → `yrSumsSaid()`, `yrTimes()`
- `yrMemoCards()` L45 → `yrTimes()`, `yrClock()`
- `yrTvCards()` L49 → `yrTimes()`
- `yrHomeCards()` L52 → `yrTimes()`
- `yrCountedHighlights()` L58 → `yrClock()`, `yrTimes()`
- `yrCountedRows()` L68 → `yrTimes()`

### `app/static/year-made.js`

- `yrIsos()` L11
- `yrShort()` L12
- `yrDid()` L16
- `yrCodeCards()` L18 → `yrShort()`, `yrDid()`
- `yrTorrentCards()` L27 → `yrIsos()`
- `yrSyncCards()` L30
- `yrRecipeCards()` L33
- `yrMoodCards()` L36
- `yrTripCards()` L39
- `yrPeopleCards()` L41
- `yrCallCards()` L44
- `yrMadeHighlights()` L49 → `yrIsos()`
- `yrMadeRows()` L62 → `yrIsos()`, `yrShort()`

### `app/static/year-months.js`

- `yrNumbers()` L9
- `yrEra()` L10
- `yrMost()` L12
- `yrDone()` L18 → `yrEra()`, `yrNumbers()`
- `yrOn()` L19 → `yrEra()`, `yrNumbers()`
- `yrMarks()` L22 → `yrDone()`, `yrMost()`, `yrOn()`, `yrEra()`, `yrNumbers()`
- `yrHighlights()` L44 → `yrTo()`, `yrMarks()`
- `yrRow()` L73
- `yrHighlightCards()` L78 → `yrHighlights()`
- `yrChapters()` L91
- `yrChapterCard()` L108 → `yrRow()`
- `yrEntry()` L119
- `yrJournalCards()` L124 → `yrEntry()`
- `yrWith()` L134 → `yrEra()`
- `yrTo()` L135
- `yrMonthsCard()` L137 → `yrMarks()`, `yrWith()`, `yrEra()`, `yrTo()`
- `yrMonthCard()` L146 → `yrEra()`, `yrMarks()`, `yrDone()`, `yrEntry()`, `yrRow()`, `yrTo()`
- `yrBaseCard()` L161 → `yrRow()`

### `app/static/year-music.js`

- `yrCover()` L9
- `yrPlay()` L10
- `yrSong()` L14 → `yrCover()`, `yrPlay()`
- `yrShare()` L15
- `yrBars()` L17
- `yrHourly()` L19
- `yrMusicCards()` L43
- `yrTune()` L56
- `yrQuiet()` L57
- `yrFade()` L59
- `yrPlayer()` L69
- `yrHear()` L79 → `yrQuiet()`, `yrPlayer()`, `yrFade()`
- `yrSound()` L101 → `yrTune()`, `yrQuiet()`, `yrHear()`
- `yrClose()` L109 → `yrHear()`

### `app/static/year-view.js`

- `openYear()` L19 → `yvLoad()`
- `yvMonth()` L26
- `yvLoad()` L28 → `yvGrid()`, `yvCard()`
- `yvGrid()` L62 → `yvMonth()`
- `yvCard()` L83 → `yvMonth()`
- `yvDay()` L95
- `yvTop()` L96

### `app/static/year.js`

- `yrNumber()` L21
- `yrMany()` L22 → `yrNumber()`
- `yrDate()` L23
- `yrMonth()` L24
- `openWrapped()` L26 → `yrGo()`, `yrLoad()`
- `yrLoad()` L50 → `yrTone()`, `yrFirst()`, `yrDraw()`
- `yrTone()` L78
- `yrGo()` L79
- `yrDraw()` L86 → `yrGo()`, `yrTone()`
- `yrButton()` L105
- `yrSay()` L106
- `yrBig()` L107
- `yrTop()` L108
- `yrMonths()` L111 → `yrMonth()`, `yrNumber()`
- `yrFirst()` L117 → `openWrapped()`, `yrButton()`, `yrBig()`, `yrSay()`
- `yrHours()` L126
- `yrPhoto()` L131 → `yrDate()`
- `yrPlaylist()` L160
- `yrSums()` L172 → `yrNumber()`
- `yrLast()` L177 → `yrSums()`, `yrBig()`, `yrButton()`, `yrPicture()`, `yrSay()`
- `yrPicture()` L182

### `app/static/years.js`

- `ysKept()` L18
- `ysSay()` L19
- `ysIn()` L21
- `openYears()` L23 → `ysLoad()`
- `ysLoad()` L29 → `ysKept()`, `ysSay()`, `ysEach()`
- `ysEach()` L51 → `ysIn()`, `ysSay()`, `ysNear()`
- `ysNear()` L69
- `ysGrown()` L79 → `ysKept()`, `ysLoad()`, `ysSay()`, `ysCard()`
- `ysCard()` L107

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

### `catalog/check.py`

- `say()` L24
- `read()` L28
- `differ()` L32 → `say()`
- `names()` L106 → `read()`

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

### `tests/pages/contacts.test.mjs`

- `over()` L17
- `sent()` L18
- `shown()` L19
- `opened()` L21 → `over()`
- `personPage()` L73

### `tests/pages/dialer.test.mjs`

- `left()` L14
- `posts()` L15

### `tests/pages/page.mjs`

- `.addEventListener()` L18
- `.removeEventListener()` L19
- `.dispatchEvent()` L20
- `.heard()` L25 → `.removeEventListener()`
- `Event_` L35
- `.beside()` L52
- `.nextSibling()` L53 → `.beside()`
- `.textContent()` L57 → `.replaceChildren()`
- `.put()` L59 → `Text_`
- `.append()` L65 → `.put()`
- `.prepend()` L66 → `.put()`
- `.appendChild()` L67 → `.append()`
- `.insertBefore()` L68 → `.put()`
- `.replaceChildren()` L69 → `.append()`
- `.remove()` L70
- `.before()` L71
- `.after()` L72
- `.replaceWith()` L73 → `.before()`, `.remove()`
- `.within()` L75
- `.querySelectorAll()` L76 → `.within()`, `.matches()`
- `.querySelector()` L77 → `.within()`, `.matches()`
- `Text_` L80
- `Fragment_` L85
- `dashed()` L89
- `Element_` L91
- `.constructor()` L94 → `dashed()`, `.getAttribute()`, `.hasAttribute()`, `.removeAttribute()`, `.setAttribute()`
- `.setAttribute()` L107
- `.setAttributeNS()` L108 → `.setAttribute()`
- `.getAttribute()` L109
- `.hasAttribute()` L110
- `.removeAttribute()` L111
- `.toggleAttribute()` L112 → `.removeAttribute()`, `.setAttribute()`
- `.className()` L113 → `.getAttribute()`, `.setAttribute()`
- `.value()` L115 → `.getAttribute()`
- `.tabIndex()` L117 → `.getAttribute()`, `.setAttribute()`
- `.innerHTML()` L119 → `.replaceChildren()`, `read()`
- `.insertAdjacentElement()` L121 → `.after()`, `.append()`, `.before()`, `.prepend()`
- `.matches()` L122 → `fits()`
- `.click()` L124 → `Event_`, `.dispatchEvent()`
- `.cloneNode()` L127 → `.setAttribute()`
- `get()` L137 → `.getAttribute()`, `.hasAttribute()`
- `set()` L137 → `.setAttribute()`, `.toggleAttribute()`
- `Document_` L140
- `.createElement()` L142 → `Element_`
- `.createElementNS()` L143 → `.createElement()`
- `.createTextNode()` L144 → `Text_`
- `.createDocumentFragment()` L145 → `Fragment_`
- `.getElementById()` L146 → `.within()`
- `.getElementsByTagName()` L147 → `.querySelectorAll()`
- `.documentElement()` L148 → `.querySelector()`
- `.head()` L149 → `.querySelector()`
- `.body()` L150 → `.querySelector()`
- `.getSelection()` L154
- `cut()` L159
- `one()` L161
- `fits()` L174 → `cut()`, `one()`
- `read()` L192
- `thing()` L208
- `.answer()` L215
- `.constructor()` L216 → `Document_`, `read()`, `.answer()`, `thing()`, `.addEventListener()`, `.dispatchEvent()`, `.removeEventListener()`, `.getSelection()`
- … and 55 less-connected functions

### `tests/pages/parts.test.mjs`

- `words()` L12
- `server()` L13

### `tests/run.sh`

- `contained()` L15
- `server()` L19 → `contained()`
- `pages()` L23 → `contained()`

### `tests/server/test_calls.py`

- `kept()` L11
- `Keeping` L16
- `.test_kept_when_phones_list_is_saved()` L17 → `.post()`, `kept()`, `at()`
- `.test_each_once_and_still_there_when_recents_move_on()` L21 → `clock_set()`, `kept()`
- `.test_an_older_list_or_the_clocks_adds_nothing()` L26 → `clock_set()`, `kept()`
- `.test_what_makes_no_sense_is_left_out()` L32 → `kept()`
- `.test_only_yours_to_read()` L36 → `.dialled()`
- `Forgetting` L41
- `.setUp()` L42 → `.setUp()`, `.dialled()`
- `.test_one()` L46 → `.post()`, `kept()`
- `.test_another_number_at_that_time_stays()` L52 → `.post()`, `kept()`
- `.test_all()` L56 → `.post()`, `kept()`
- `.test_one_with_a_very_long_number()` L60 → `.post()`, `kept()`
- `.test_bad_input_forgets_nothing()` L67 → `.post()`, `kept()`
- `.test_a_time_that_isnt_one_is_refused()` L76 → `.post()`, `kept()`
- `.test_only_from_your_own_page()` L82 → `.post()`, `kept()`
- `Counting` L88
- `.setUp()` L89 → `.setUp()`, `.dialled()`
- `.days()` L93
- `.test_days()` L96 → `.days()`, `card()`
- `.test_made_and_written_down_is_one_call()` L101 → `.days()`
- `.test_a_day_ends_where_you_are()` L106 → `.days()`
- `.test_most_are_counted_and_the_last_ones_shown()` L110 → `at()`, `.days()`
- `.test_year()` L115
- `.test_year_by_its_address()` L122 → `.get()`
- `.test_without_monica()` L126 → `without()`, `.days()`
- `.test_monica_away()` L130 → `.days()`
- `.test_without_an_address_book_it_says_the_name_it_was_called_by()` L134 → `no_address_book()`, `.days()`

### `tests/server/test_company.py`

- `With` L10
- `.setUp()` L11 → `.setUp()`, `.dialled()`
- `.days()` L15
- `.test_days()` L18 → `.days()`, `card()`
- `.test_you_arent_company()` L24 → `.days()`, `write()`
- `.test_a_first_name_two_people_have_is_nobody()` L29 → `.days()`
- `.test_a_birthday_isnt_being_with_them()` L32 → `.days()`
- `.test_what_hasnt_happened_yet_doesnt_count()` L35 → `.days()`
- `.test_a_photo_after_midnight_is_the_new_day()` L39 → `.days()`
- `.test_photos_that_come_in_pages()` L42 → `.days()`
- `.test_a_face_you_linked_yourself()` L46 → `card()`, `write()`, `.days()`
- `.test_an_app_thats_away_leaves_the_others()` L50 → `.days()`, `forget_kept()`
- `.test_only_photos()` L58 → `without()`, `.days()`, `card()`
- `.test_year()` L63 → `card()`
- `.test_year_and_a_trips_part_by_their_addresses()` L70 → `.get()`
- `Over` L77
- `.setUp()` L78 → `.setUp()`, `.dialled()`
- `.mira()` L82 → `card()`
- `.test_years()` L85 → `.mira()`
- `.test_trips_and_towns()` L90 → `.mira()`
- `.test_only_their_photos_are_asked_for()` L95 → `.mira()`
- `.test_found_by_their_address_in_an_event()` L99 → `card()`
- `.test_an_app_thats_away_leaves_the_others()` L103 → `.mira()`, `forget_kept()`
- `.test_someone_who_is_in_immich_twice()` L110 → `card()`, `write()`, `.mira()`, `photo()`, `forget_kept()`
- `.test_monicas_person_without_an_address_book()` L118 → `no_address_book()`
- `.test_made_and_written_down_is_one_call_without_an_address_book()` L123 → `no_address_book()`
- `.test_nobody_youve_met()` L127 → `card()`
- `Address` L131
- `.over()` L134 → `.get()`
- `.test_over()` L137 → `.dialled()`, `.over()`, `card()`
- `.test_found_by_the_number_alone()` L142 → `.dialled()`, `no_address_book()`, `.over()`
- `.test_bad_input()` L148 → `.over()`, `.ask()`
- `.test_odd_input_is_answered()` L154 → `.over()`
- `.test_the_other_parts_still_answer()` L160 → `.over()`

### `tests/server/test_lookback.py`

- `Days` L7
- `.setUp()` L8 → `.dialled()`, `.setUp()`
- `.look()` L12 → `.get()`
- `.test_calls()` L15 → `.look()`
- `.test_people()` L19 → `.look()`
- `.test_trips()` L23 → `.look()`
- `.test_videos_but_for_what_played_in_adleros()` L29 → `.look()`
- `.test_videos_without_jellyfin_or_with_it_away()` L33 → `without()`, `.look()`
- `.test_the_days_have_to_be_days()` L39 → `.look()`
- `Grown` L48
- `.grown()` L53 → `.get()`
- `.test_every_new_number()` L56 → `.dialled()`, `.grown()`
- `.test_only_the_days_up_to_that_one()` L65 → `.dialled()`, `.grown()`
- `.test_kept_for_the_next_time()` L71 → `.grown()`
- `.test_not_set_up_away_or_not_a_part()` L77 → `without()`, `.grown()`
- `.test_nothing_at_all()` L86 → `.grown()`
- `Refused` L90
- `.test_answers()` L93 → `.get()`
- `.test_counting_goes_on()` L99

### `tests/server/test_mcp.py`

- `Tools` L7
- `.setUp()` L8 → `.dialled()`, `write()`, `.setUp()`
- `.test_look_back()` L13 → `.tool()`
- `.test_look_back_with_fewer_apps()` L17 → `.tool()`
- `.test_a_year()` L22 → `.tool()`
- `.test_how_years_compare()` L27 → `.tool()`
- `.test_a_person_with_the_years()` L33 → `card()`, `.tool()`
- `.test_a_person_with_fewer_apps()` L38 → `card()`, `.tool()`
- `.test_search_everything()` L44 → `.tool()`
- `.test_search_only_where_the_key_may()` L48 → `.tool()`
- `.test_an_app_thats_away_leaves_the_others()` L51 → `.tool()`
- `.test_qbittorrent_refusing_leaves_the_others()` L56 → `.tool()`
- `.test_bad_input()` L61 → `.tool()`

### `tests/server/test_search.py`

- `Search` L7
- `.find()` L8 → `.get()`
- `.test_trips_with_it_in_the_name_first()` L13 → `.find()`
- `.test_trips_by_note_list_and_day()` L16 → `.find()`
- `.test_places_but_no_hidden_ones()` L22 → `.find()`
- `.test_recipes()` L26 → `.find()`
- `.test_documents()` L30 → `.find()`
- `.test_code()` L34 → `.find()`
- `.test_torrents()` L37 → `.find()`
- `.test_every_word_has_to_be_there()` L41 → `.find()`
- `.test_six_at_most()` L46 → `.find()`
- `.test_a_list_is_kept_while_you_type()` L50 → `.find()`
- `.test_one_letter_finds_nothing_and_asks_nobody()` L58 → `.find()`
- `.test_not_set_up_is_nothing_found()` L63 → `without()`, `.find()`
- `.test_away_is_said_and_not_kept()` L69 → `.get()`, `.find()`
- `.test_no_such_place()` L77 → `.get()`, `.ask()`

### `tests/server/world.py`

- `at()` L38
- `utc()` L43 → `at()`
- `photo()` L47 → `utc()`
- `event()` L59
- `seen()` L87
- `moment()` L101
- `immich()` L105 → `moment()`
- `monica()` L118
- `mealie()` L129
- `gitea()` L133
- `qbittorrent()` L137
- `paperless()` L141
- `jellyfin()` L149
- `Stand` L156
- `.do_GET()` L157
- `.log_message()` L174
- `Many` L178
- `serve()` L183 → `Many`
- `Quiet` L208
- `.log_message()` L209
- `forget_kept()` L216
- `write()` L227
- `start_over()` L231 → `fill()`
- `fill()` L246 → `at()`, `write()`
- `mailbox()` L284
- `card()` L289
- `no_address_book()` L294
- `without()` L301
- `World` L313
- `.setUp()` L317 → `forget_kept()`, `start_over()`
- `.dialled()` L327
- `.ask()` L331
- `.get()` L345 → `.ask()`
- `.post()` L348 → `.ask()`
- `.tool()` L351 → `.post()`
