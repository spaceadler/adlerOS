# Codemap: adleros

← [README](README.md)

> Generated from commit `f2b2a16` by `scripts/codemap.py`. Regenerate it from the workspace root with `python3 scripts/codemap.py adleros`; don't edit it by hand.

## Files

Each box is a source file and its function count; an arrow means calls into that file.

```mermaid
flowchart LR
    n_app_static_music_js["app/static/music.js · 142"]
    n_app_static_app_js["app/static/app.js · 126"]
    n_app_static_luna_js["app/static/luna.js · 116"]
    n_app_static_windows_js["app/static/windows.js · 98"]
    n_app_static_bigui_js["app/static/bigui.js · 98"]
    n_app_static_files_js["app/static/files.js · 91"]
    n_app_static_books_js["app/static/books.js · 79"]
    n_app_static_podcasts_js["app/static/podcasts.js · 78"]
    n_app_static_gallery_js["app/static/gallery.js · 74"]
    n_agent_apps_py["agent/apps.py · 74"]
    n_app_static_calendar_js["app/static/calendar.js · 73"]
    n_app_static_terminal_js["app/static/terminal.js · 61"]
    n_app_static_settings_js["app/static/settings.js · 55"]
    n_app_static_desk_js["app/static/desk.js · 55"]
    n_app_static_tasks_js["app/static/tasks.js · 52"]
    n_app_static_store_js["app/static/store.js · 43"]
    n_app_static_clock_js["app/static/clock.js · 42"]
    n_app_static_tiling_js["app/static/tiling.js · 42"]
    n_app_static_menubar_js["app/static/menubar.js · 39"]
    n_app_ical_py["app/ical.py · 38"]
    n_app_static_documents_js["app/static/documents.js · 37"]
    n_app_static_tv_js["app/static/tv.js · 34"]
    n_app_static_car_js["app/static/car.js · 34"]
    n_app_static_videos_js["app/static/videos.js · 33"]
    n_agent_terminal_py["agent/terminal.py · 31"]
```

(92 smaller files not drawn.)

## Hubs

The most connected functions: where a change reaches furthest.

| Function | Where | Called by | Calls |
|---|---|---|---|
| `locate()` | `app/features/files.py:81` | 37 | 2 |
| `muSong()` | `app/static/music.js:59` | 35 | 0 |
| `write_private()` | `app/core/util.py:13` | 31 | 0 |
| `calendar_write()` | `app/features/calendar.py:175` | 1 | 29 |
| `muCurrent()` | `app/static/music.js:63` | 28 | 0 |
| `tkShow()` | `app/static/tasks.js:190` | 18 | 7 |
| `installed_apps()` | `app/features/apps.py:83` | 21 | 3 |
| `calEditor()` | `app/static/calendar.js:1122` | 2 | 20 |
| `install_setting()` | `app/core/settings.py:50` | 21 | 1 |
| `mdFolderOf()` | `app/static/luna.js:27` | 22 | 0 |
| `calShowEvent()` | `app/static/calendar.js:692` | 4 | 17 |
| `calTimeGrid()` | `app/static/calendar.js:556` | 1 | 20 |
| `load_settings()` | `app/core/settings.py:18` | 21 | 0 |
| `mdOpen()` | `app/static/luna.js:522` | 15 | 6 |
| `wireFiles()` | `app/static/files.js:1053` | 1 | 20 |

```mermaid
flowchart LR
    n_app_features_files_locate["locate()"]
    n_app_static_music_musong["muSong()"]
    n_app_core_util_write_private["write_private()"]
    n_app_features_calendar_calendar_write["calendar_write()"]
    n_app_static_music_mucurrent["muCurrent()"]
    n_app_static_tasks_tkshow["tkShow()"]
    n_app_features_apps_installed_apps["installed_apps()"]
    n_app_static_calendar_caleditor["calEditor()"]
    n_app_core_settings_install_setting["install_setting()"]
    n_app_static_luna_mdfolderof["mdFolderOf()"]
    n_app_static_calendar_calshowevent["calShowEvent()"]
    n_app_static_calendar_caltimegrid["calTimeGrid()"]
    n_app_core_settings_load_settings["load_settings()"]
    n_app_static_luna_mdopen["mdOpen()"]
    n_app_static_files_wirefiles["wireFiles()"]
    n_app_static_calendar_caltimegrid --> n_app_static_calendar_calshowevent
```

## Functions

### `agent/agent.py`

- `stamp()` L60
- `log()` L64
- `write_private()` L70
- `rewrite()` L79
- `save_job()` L89 → `write_private()`
- `prune_jobs()` L93
- `read_request()` L102
- `load_actions()` L119
- `validate_params()` L131
- `set_config()` L159 → `rewrite()`
- `expand()` L176
- `run()` L192 → `save_job()`
- `run_for_result()` L217
- `process()` L236 → `read_request()`, `log()`, `stamp()`, `validate_params()`, `save_job()`, `set_config()`, `expand()`, `run_for_result()`, `run()`
- `main()` L304 → `load_actions()`, `process()`, `prune_jobs()`

### `agent/apps.py`

- `say()` L110
- `read_env()` L114
- `rewrite()` L132
- `compose_file()` L153
- `folder_compose_files()` L165 → `compose_file()`
- `setting()` L182 → `read_env()`
- `catalog()` L186
- `registry_app()` L202
- `registry_apps()` L220 → `registry_app()`
- `catalog_app()` L246 → `folder_compose_files()`
- `every_app()` L252 → `read_env()`, `catalog()`, `catalog_app()`, `registry_apps()`, `store_templates()`
- `all_apps()` L273 → `every_app()`
- `docker_env()` L280
- `compose()` L286 → `untrusted()`, `say()`, `docker_env()`
- `run_installer()` L297 → `say()`, `docker_env()`
- `containers()` L305 → `docker_env()`
- `app_status()` L336 → `containers()`, `summarize()`
- `usage()` L363 → `docker_env()`, `app_status()`, `parse_bytes()`
- `scoped()` L400
- `pre_start()` L405 → `untrusted()`, `say()`, `docker_env()`, `read_env()`
- `start()` L419 → `pre_start()`, `say()`, `compose()`, `first_failure()`, `scoped()`
- `stop()` L430 → `compose()`, `first_failure()`, `scoped()`
- `restart()` L434 → `app_status()`, `say()`, `start()`, `compose()`, `first_failure()`, `scoped()`
- `update()` L441 → `compose()`, `first_failure()`, `scoped()`, `say()`, `start()`
- `logs()` L450 → `scoped()`, `docker_env()`
- `remove_containers()` L468 → `compose()`, `first_failure()`, `scoped()`
- `set_chosen()` L475 → `read_env()`, `catalog()`, `rewrite()`
- `set_setting()` L491 → `rewrite()`
- `set_roots()` L506 → `untrusted()`, `set_setting()`, `say()`
- `write_record()` L526 → `write_private()`
- `set_registry_installed()` L533 → `write_record()`
- `delete()` L537 → `remove_containers()`, `say()`, `forget()`, `set_registry_installed()`, `set_chosen()`, `run_installer()`
- `install()` L555 → `set_registry_installed()`, `start()`, `store_install()`, `set_chosen()`, `say()`, `run_installer()`
- `image_path()` L570
- `known_apps()` L580
- `classify()` L598 → `image_path()`, `known_apps()`
- `host_address()` L626 → `setting()`
- `new_app_id()` L648 → `slug()`, `catalog()`
- `store_install()` L704 → `apps_dir()`, `registry_apps()`, `free_port()`, `setting()`, `render_env()`, `rewrite()`, `make_mount_dirs()`, `say()`, `host_address()`, `compose()`, +1
- `plan_file()` L746 → `classify()`, `backing()`
- `record_for()` L788 → `backing()`, `web_port()`, `image_path()`, `new_app_id()`, `host_address()`
- `discover()` L814 → `setting()`, `say()`, `every_app()`, `known_apps()`, `web_writable()`, `find_compose_files()`, `services()`, `plan_file()`, `record_for()`, `write_record()`, +1
- `proxy_hosts()` L859 → `host_address()`, `registry_apps()`
- `use_proxy_addresses()` L886 → `proxy_hosts()`, `registry_apps()`, `host_address()`, `services()`, `write_record()`, `say()`
- `first_failure()` L919
- `web_writable()` L932 → `setting()`
- `untrusted()` L944 → `web_writable()`
- `importable()` L949 → `untrusted()`
- `services()` L963 → `docker_env()`
- `find_compose_files()` L997 → `compose_file()`
- `scan()` L1016 → `every_app()`, `find_compose_files()`, `importable()`, `taken_services()`, `services()`
- `import_app()` L1054 → `importable()`, `services()`, `every_app()`, `taken_services()`, `new_app_id()`, `classify()`, `write_record()`, `say()`
- `add_site()` L1100 → `every_app()`, `new_app_id()`, `write_record()`, `say()`
- `forget()` L1130 → `registry_app()`, `say()`
- `set_url()` L1144 → `registry_app()`, `host_address()`, `say()`, `write_record()`
- `firefox_container()` L1168 → `docker_env()`
- `firefox_prefs()` L1204 → `rewrite()`
- `firefox_quit()` L1224 → `registry_apps()`, `firefox_container()`, `firefox_prefs()`, `docker_env()`
- `firefox_url()` L1238 → `registry_apps()`, `firefox_container()`, `firefox_prefs()`, `docker_env()`
- `main()` L1281 → `firefox_url()`, `firefox_quit()`, `discover()`, `scan()`, `set_roots()`, `import_app()`, `add_site()`, `forget()`, `set_url()`, `all_apps()`, +4
- … and 14 less-connected functions

### `agent/connect.py`

- `say()` L39
- `read_env()` L43
- `set_setting()` L62
- `Install` L85
- `.__init__()` L89 → `.registry()`, `read_env()`
- `.registry()` L118
- `.env()` L128 → `read_env()`
- `.url()` L131 → `.env()`
- `.folder()` L138
- `call()` L144
- `said()` L161
- `wait_for()` L172 → `say()`
- `Terminal` L191
- `.__init__()` L194
- `.ask()` L202
- `.yes()` L210 → `.ask()`
- `.password()` L213
- `.new_password()` L216 → `.password()`, `say()`
- `paperless()` L229 → `read_env()`, `call()`, `wait_for()`, `set_setting()`, `said()`, `say()`
- `immich()` L256 → `call()`, `wait_for()`, `said()`, `say()`, `set_setting()`
- `subsonic_ok()` L300 → `call()`
- `navidrome()` L308 → `call()`, `wait_for()`, `say()`, `said()`, `subsonic_ok()`, `set_setting()`
- `main()` L350 → `Install`, `Terminal`, `say()`

### `agent/files.py`

- `setting()` L35
- `folder()` L48
- `places()` L53 → `folder()`, `setting()`
- `Refused` L64
- `locate()` L68 → `Refused`
- `files_path()` L96
- `good_name()` L101
- `changeable()` L106 → `Refused`
- `unique_name()` L112
- `move()` L121
- `copy()` L134
- `op_text()` L143 → `locate()`, `changeable()`, `Refused`, `files_path()`
- `op_mkdir()` L165 → `locate()`, `good_name()`, `Refused`, `files_path()`
- `op_rename()` L176 → `locate()`, `changeable()`, `good_name()`, `Refused`, `files_path()`
- `op_delete()` L188 → `Refused`, `locate()`, `changeable()`, `files_path()`, `move()`
- `op_restore()` L202 → `locate()`, `move()`, `unique_name()`
- `op_transfer()` L225 → `locate()`, `Refused`, `changeable()`, `unique_name()`, `copy()`, `move()`, `files_path()`
- `read_request()` L245 → `Refused`
- `main()` L265 → `read_request()`, `setting()`, `Refused`, `places()`

### `agent/maint`

- `run()` L9

### `agent/tailscale.py`

- `ts()` L24
- `status()` L28 → `ts()`
- `host_path()` L46 → `places()`, `locate()`
- `get()` L58 → `places()`, `host_path()`, `ts()`, `move()`, `unique_name()`
- `send()` L91 → `host_path()`, `ts()`

### `agent/terminal.py`

- `log()` L63
- `setting()` L67
- `enabled()` L80 → `setting()`
- `login_shell()` L84
- `start_folder()` L97 → `setting()`
- `ours()` L106
- `write_ended()` L115
- `read_small()` L122
- `set_size()` L128
- `message()` L134
- `bind_here()` L138
- `Window` L151
- `.__init__()` L154
- `.messages()` L159
- `Session` L172
- `.__init__()` L173 → `bind_here()`, `login_shell()`, `start_folder()`, `set_size()`, `log()`
- `.read_shell()` L213 → `message()`, `.send()`
- `.write_shell()` L235
- `.send()` L244 → `log()`, `.drop()`
- `.accept()` L250 → `Window`, `message()`, `.send()`, `.redraw()`
- `.redraw()` L269
- `.read_window()` L277 → `.drop()`, `.resize()`, `log()`
- `.write_window()` L301 → `.drop()`
- `.drop()` L310
- `.resize()` L314 → `set_size()`
- `.wanted_closed()` L324
- `.end()` L327 → `write_ended()`, `message()`, `.drop()`, `log()`
- `new_requests()` L371 → `ours()`, `read_small()`, `refuse()`
- `refuse()` L397 → `log()`, `write_ended()`
- `tidy()` L408 → `ours()`
- `main()` L426 → `enabled()`, `new_requests()`, `refuse()`, `Session`, `tidy()`

### `app/core/auth.py`

- `admin_until()` L21
- `admin_left()` L28 → `admin_until()`
- `admin_on()` L34 → `admin_until()`
- `admin_switch()` L44
- `hash_password()` L58
- `password_ok()` L64 → `load_settings()`
- `_sign()` L85 → `load_settings()`
- `new_session()` L93 → `_sign()`
- `session_id()` L103 → `_sign()`
- `revoke()` L126 → `session_id()`
- `lockout_remaining()` L139
- `record_failure()` L150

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
- `abs_item()` L148 → `abs_json()`, `pods_text()`, `abs_episode()`
- `abs_play()` L177 → `abs_json()`
- `abs_sync()` L193 → `abs_json()`
- `abs_podcast_library()` L206 → `abs_json()`
- `abs_subscribe()` L214 → `abs_podcast_library()`, `abs_json()`
- `abs_feed_episodes()` L241 → `abs_json()`
- `abs_download()` L260 → `abs_feed_episodes()`, `abs_json()`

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

- `caldav()` L37 → `install_setting()`, `installed_apps()`
- `dav()` L48
- `dav_responses()` L72
- `dav_href()` L87
- `caldav_home()` L91 → `dav_responses()`, `dav_href()`, `dav()`
- `caldav_calendars()` L116 → `dav()`, `dav_responses()`
- `caldav_events()` L143 → `dav()`, `dav_responses()`, `parse()`, `events()`
- `calendar_state()` L163 → `caldav()`, `caldav_home()`, `caldav_calendars()`, `caldav_events()`
- `dav_raw()` L187

### `app/features/calendar.py`

- `calendar_fields()` L18
- `cal_master()` L56 → `prop()`
- `cal_start()` L62 → `prop()`, `value_of()`
- `cal_wall()` L69
- `cal_aware()` L78
- `cal_encode()` L82 → `when_text()`, `put()`
- `cal_until_text()` L93
- `cal_rule()` L103 → `cal_until_text()`, `rrule_text()`
- `cal_stamp()` L115 → `put()`, `prop()`
- `cal_text()` L124 → `escape()`, `put()`, `remove()`
- `cal_zones_used()` L138 → `prop()`, `named_zone()`, `vtimezone()`
- `cal_shift()` L148
- `cal_times()` L154 → `remove()`, `cal_encode()`, `cal_wall()`
- `calendar_find()` L166
- `calendar_write()` L175 → `caldav()`, `calendar_state()`, `calendar_fields()`, `cal_times()`, `cal_text()`, `cal_rule()`, `add()`, `put()`, `cal_stamp()`, `cal_zones_used()`, +19
- `rid_of()` L244 → `prop()`, `value_of()`, `cal_wall()`
- `match()` L251 → `rid_of()`
- `send()` L254 → `dav_raw()`
- `first_start()` L258 → `cal_wall()`
- `cal_span()` L388 → `prop()`, `value_of()`, `duration()`
- `cal_split()` L396 → `prop()`, `events()`, `rrule()`, `starts()`, `put()`, `props()`, `values_of()`, `cal_wall()`, `remove()`, `add()`, +2
- `calendar_status()` L439 → `caldav()`, `calendar_state()`
- `calendar_events()` L458 → `named_zone()`, `calendar_state()`, `expand()`

### `app/features/car.py`

- `car_text()` L19
- `car_places_clean()` L23 → `car_text()`
- `car_places()` L42 → `car_places_clean()`
- `car_places_set()` L49 → `car_places_clean()`, `write_private()`

### `app/features/carddav.py`

- `carddav()` L45 → `install_setting()`, `caldav()`
- `carddav_books()` L53 → `dav()`, `dav_responses()`, `dav_href()`
- `vcard_lines()` L93
- `vcard_prop()` L103
- `vtext()` L125
- `vesc()` L129
- `vfold()` L133
- `vcard_props()` L146 → `vcard_lines()`, `vcard_prop()`
- `vcard_label()` L152 → `vtext()`
- `vcard_bday()` L167
- `card_id()` L176
- `card_info()` L180 → `vcard_props()`, `vtext()`, `card_id()`, `vcard_label()`, `vcard_bday()`
- `card_text()` L203 → `vcard_prop()`, `vcard_props()`, `vesc()`, `vtext()`, `vfold()`
- `carddav_state()` L256 → `carddav()`, `install_setting()`, `carddav_books()`, `dav()`, `dav_responses()`, `card_info()`
- `carddav_status()` L290 → `carddav()`, `carddav_state()`
- `card_by_id()` L307 → `carddav_state()`
- `card_public()` L312
- `contacts_links()` L317
- `contacts_link()` L325 → `contacts_links()`, `write_private()`
- `monica_for()` L334 → `monica_conn()`, `contacts_links()`, `monica_json()`, `contacts_link()`, `contact_fields_body()`
- `card_detail()` L360 → `card_by_id()`, `card_public()`, `monica_conn()`, `monica_for()`, `monica_json()`, `contacts_link()`, `monica_error()`
- `card_fields()` L382
- `card_write()` L407 → `carddav()`, `card_fields()`, `card_by_id()`, `dav_raw()`, `card_text()`, `contacts_links()`, `monica_conn()`, `monica_json()`, `contact_fields_body()`, `carddav_state()`, +2

### `app/features/clock.py`

- `standby_where()` L14
- `clock_get()` L47
- `clock_set()` L55 → `clock_get()`, `write_private()`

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
- `documents_status()` L90 → `paperless()`, `paperless_json()`
- `documents_query()` L107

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

### `app/features/iptv.py`

- `iptv_settings()` L31
- `iptv_save()` L41 → `write_private()`
- `iptv_sign()` L46
- `iptv_via()` L50 → `iptv_sign()`
- `iptv_fetch()` L54
- `iptv_read_list()` L59 → `locate()`, `iptv_fetch()`
- `iptv_parse()` L70
- `iptv_channels()` L88 → `iptv_settings()`, `iptv_parse()`, `iptv_read_list()`
- `iptv_rewrite()` L107
- `via()` L109 → `iptv_via()`

### `app/features/local_media.py`

- `media_root()` L31 → `install_setting()`, `locate()`, `place_path()`
- `local_cached()` L38
- `remake()` L41 → `make()`
- `gallery_local()` L61 → `media_root()`, `local_cached()`
- `make()` L66
- `documents_local()` L93 → `local_cached()`, `media_root()`
- `make()` L98
- `exif_thumbnail()` L134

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

### `app/features/notes.py`

- `default_vault()` L35 → `install_setting()`, `locate()`
- `vault_list()` L44 → `default_vault()`, `load_settings()`, `locate()`
- `note_facts()` L54
- `vault_walk()` L83
- `vault_index()` L102 → `locate()`, `vault_walk()`, `note_facts()`
- `vault_search()` L132 → `locate()`, `vault_walk()`, `note_facts()`
- `link_target()` L159
- `link_href()` L178
- `vault_rename()` L189 → `locate()`, `vault_walk()`
- `fix_md()` L218 → `link_target()`, `link_href()`
- `fix_wiki()` L226 → `link_target()`

### `app/features/notifications.py`

- `load_notifications()` L32
- `notify()` L40 → `load_notifications()`, `write_private()`
- `update_notifications()` L50 → `load_notifications()`, `write_private()`
- `Watcher` L62
- `.__init__()` L66
- `.apps()` L74 → `installed_apps()`, `app_status()`, `notify()`
- `.jobs()` L90 → `available_apps()`, `installed_apps()`, `notify()`, `load_actions()`, `read_job()`
- `.machine()` L120 → `device_info()`, `notify()`
- `.updates()` L133 → `image_updates()`, `notify()`
- `.run()` L145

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
- `radio_open()` L111
- `radio_follow()` L133 → `radio_parse()`, `radio_open()`
- `radio_title()` L144

### `app/features/radio_logos.py`

- `_public()` L47
- `_PublicRedirects` L60
- `.redirect_request()` L63 → `_public()`
- `_web_get()` L70 → `_public()`
- `image_size()` L92
- `_logo_words()` L135
- `_logo_core()` L142
- `_logo_named()` L148 → `_logo_words()`
- `_logo_stream()` L164
- `_logo_stem()` L173
- `_logo_site()` L181
- `_radio_browser()` L187 → `_web_get()`
- `_StationPage` L202
- `.__init__()` L205 → `.__init__()`
- `.handle_starttag()` L209 → `.handle_starttag()`
- `radio_logo_find()` L217 → `_logo_core()`, `_logo_words()`, `_logo_stream()`, `radio_open()`, `_radio_browser()`, `_logo_stem()`, `_logo_site()`, `_logo_named()`, `_web_get()`, `_StationPage`, +1
- `_logo_key()` L347
- `radio_logo_file()` L351 → `_logo_key()`
- `radio_logo_due()` L360 → `radio_logo_file()`, `_logo_key()`
- `radio_logo_look()` L370 → `radio_logo_find()`, `radio_stations()`, `_logo_key()`, `write_private()`
- `_radio_logos_look()` L391 → `radio_logo_due()`, `radio_stations()`, `radio_logo_look()`
- `radio_logos_soon()` L405 → `radio_logo_due()`, `radio_stations()`
- `radio_logo_forget()` L415 → `_logo_key()`
- `radio_listed()` L423 → `radio_stations()`, `_logo_key()`

### `app/features/search.py`

- `search_key()` L28
- `index_places()` L33 → `places_on()`, `nested()`, `search_key()`
- `search_indexer()` L66 → `index_places()`
- `partly()` L71
- `search_files()` L88 → `file_kind()`, `search_key()`

### `app/features/shares.py`

- `shares()` L27
- `share_paths()` L40 → `shares()`
- `share_file()` L48 → `shares()`, `locate()`

### `app/features/status.py`

- `_up()` L19 → `local_address()`
- `app_status()` L40 → `port_status()`
- `port_status()` L48

### `app/features/tasks.py`

- `tasks_local()` L23
- `tasks_local_save()` L36 → `write_private()`
- `local_id()` L40
- `local_projects()` L46
- `tasks_status()` L52 → `vikunja()`, `vk()`, `tasks_move_in()`
- `tasks_connected()` L72 → `vikunja()`
- `tasks_move_in()` L77 → `vk_body()`, `tasks_local_save()`, `tasks_local()`, `vk_projects()`, `vk_all()`, `vk()`
- `vk_body()` L124 → `task_html()`
- `task_fields()` L151
- `tasks_read()` L201 → `tasks_connected()`, `tasks_read_local()`, `vk_projects()`, `vk_all()`, `vk_id()`, `vk()`, `vk_task()`, `vk_date()`
- `tasks_read_local()` L239 → `tasks_local()`, `local_projects()`
- `tasks_write()` L273 → `tasks_connected()`, `tasks_local()`, `tasks_write_local()`, `tasks_local_save()`, `vk_id()`, `task_fields()`, `vk_body()`, `vk()`, `vk_projects()`, `vk_task()`
- `task_next_due()` L384
- `tasks_write_local()` L404 → `task_fields()`, `local_id()`, `task_next_due()`, `local_projects()`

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

### `app/features/transfers.py`

- `start_task()` L21
- `run()` L29 → `work()`
- `tree_size()` L41
- `copy_item()` L54
- `remove_item()` L72
- `transfer()` L79 → `start_task()`, `unique_name()`
- `work()` L93 → `copy_item()`, `remove_item()`, `tree_size()`, `unique_name()`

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
- `rrule()` L218
- `month_days()` L241
- `nth()` L247
- `period()` L260 → `day_in()`, `month_days()`, `nth()`
- `day_in()` L321 → `month_days()`
- `periods_before()` L326
- `starts()` L340 → `periods_before()`, `period()`
- `until_of()` L373 → `value_of()`, `local()`
- `instant()` L387
- `expand()` L392 → `rrule()`, `local()`, `starts()`, `until_of()`, `add_occurrence()`
- `sort_key()` L437
- `add_occurrence()` L441 → `instant()`, `iso()`
- `iso()` L471
- `escape()` L477
- `fold()` L482
- `param_text()` L497
- `serialize()` L504 → `fold()`
- `emit()` L509 → `param_text()`
- `_reindex()` L525
- `remove()` L531 → `_reindex()`
- `put()` L537 → `_reindex()`
- `add()` L551
- `when_text()` L555
- `offset_text()` L569
- `vtimezone()` L576 → `offset_text()`, `month_days()`
- `rrule_text()` L612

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

- `status()` L20 → `calendar_status()`
- `events()` L26 → `calendar_events()`
- `event()` L31 → `named_zone()`, `calendar_write()`

### `app/routes/car.py`

- `places()` L11 → `car_places()`
- `set_places()` L16 → `car_places_set()`
- `synced()` L20 → `clock_get()`, `clock_set()`, `get()`, `post()`
- `read()` L22 → `clock_get()`
- `write()` L25 → `clock_set()`
- `standby()` L37 → `standby_where()`

### `app/routes/contacts.py`

- `address_book()` L20
- `asking()` L23
- `monica()` L35 → `contacts_status()`, `monica_error()`
- `asking()` L38 → `contacts_status()`, `monica_error()`
- `status()` L49 → `contacts_status()`
- `cards_status()` L55 → `carddav_status()`
- `cards()` L61 → `carddav_state()`, `card_public()`
- `card()` L68 → `card_detail()`
- `card_photo()` L76 → `card_by_id()`, `vcard_props()`
- `people()` L97 → `contacts_list()`
- `person()` L104 → `contact_detail()`
- `connect()` L111 → `contacts_connect()`
- `card_change()` L118 → `card_write()`
- `monica_change()` L134 → `contacts_write()`, `contacts_status()`, `monica_error()`

### `app/routes/documents.py`

- `stream()` L22 → `paperless_open()`, `content_type()`, `attachment()`
- `document()` L39
- `status()` L50 → `documents_status()`
- `local()` L56 → `documents_local()`
- `documents()` L62 → `documents_query()`, `paperless_json()`
- `meta()` L68 → `paperless_all()`
- `doc()` L78 → `document()`, `paperless_json()`
- `metadata()` L86 → `document()`, `paperless_json()`
- `thumb()` L94 → `document()`, `stream()`
- `preview()` L102 → `document()`, `stream()`
- `download()` L110 → `document()`, `stream()`
- `upload()` L117 → `good_name()`, `paperless_post_file()`
- `upload_path()` L132 → `locate()`, `paperless_post_file()`
- `save()` L143 → `locate()`, `good_name()`, `unique_name()`, `paperless_open()`, `place_path()`

### `app/routes/files.py`

- `changes_files()` L29
- `changing()` L32
- `in_trash()` L38
- `root_refused()` L42 → `terminal_enabled()`
- `root_change()` L53 → `root_refused()`, `root_request()`
- `folder()` L66 → `places_on()`, `place_host()`, `locate()`, `list_folder()`, `share_paths()`, `place_path()`, `root_writes()`, `terminal_enabled()`
- `trash()` L97 → `trash_items()`
- `search()` L102 → `search_files()`
- `transfers()` L107
- `folder_zip()` L114 → `locate()`
- `text()` L122 → `locate()`, `place_path()`, `root_writes()`
- `raw()` L138 → `locate()`
- `shared_file()` L146 → `share_file()`
- `share()` L158 → `locate()`, `shares()`, `place_path()`, `write_private()`
- `unshare()` L180 → `locate()`, `place_path()`, `shares()`, `write_private()`
- `save_text()` L197 → `locate()`, `is_top()`, `in_trash()`, `place_path()`, `root_change()`
- `mkdir()` L228 → `locate()`, `good_name()`, `in_trash()`, `place_path()`, `root_change()`
- `rename()` L243 → `locate()`, `good_name()`, `is_kept()`, `in_trash()`, `place_path()`, `root_change()`
- `delete()` L258 → `locate()`, `is_kept()`, `in_trash()`, `place_path()`, `root_refused()`, `to_trash()`, `root_change()`
- `move_or_copy()` L279 → `locate()`, `in_trash()`, `is_kept()`, `place_path()`, `root_change()`, `transfer()`
- `move()` L302 → `move_or_copy()`
- `copy()` L308 → `move_or_copy()`
- `out_of_trash()` L312 → `trash_slot()`, `locate()`, `unique_name()`, `root_change()`
- `restore()` L350 → `out_of_trash()`
- `empty_trash()` L356 → `trash_items()`, `out_of_trash()`
- `upload()` L362 → `locate()`, `good_name()`, `unique_name()`, `place_path()`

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

### `app/routes/home.py`

- `healthz()` L23
- `page()` L28
- `page_by_name()` L33
- `static()` L38
- `wallpaper()` L43 → `selected_wallpaper_id()`, `wallpaper_path()`
- `dock_icon()` L54 → `dock_icon_path()`
- `apps()` L62 → `installed_apps()`, `placed()`, `app_status()`, `read_env_file()`, `display_name()`, `search_url()`, `dock_pins()`, `app_folders()`, `admin_left()`, `load_settings()`, +4
- `app_icon_image()` L85 → `app_icon()`
- `widgets()` L94 → `selected_widgets()`, `widget_data()`
- `frame()` L99 → `installed_apps()`, `frame_answer()`
- `updates()` L108 → `image_updates()`
- `notifications()` L114 → `load_notifications()`
- `notifications_change()` L120 → `update_notifications()`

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

### `app/routes/notes.py`

- `changes_notes()` L13
- `changing()` L16
- `vaults()` L23 → `load_settings()`, `vault_list()`, `default_vault()`
- `index()` L32 → `vault_index()`
- `search()` L38 → `vault_search()`
- `rename()` L44 → `vault_rename()`
- `choose_vault()` L55 → `load_settings()`, `locate()`, `good_name()`, `place_path()`, `save_settings()`, `vault_list()`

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

### `app/routes/session.py`

- `session()` L12
- `login()` L17 → `lockout_remaining()`, `password_ok()`, `record_failure()`, `session_id()`, `new_session()`
- `logout()` L40 → `revoke()`
- `change_password()` L48 → `lockout_remaining()`, `password_ok()`, `record_failure()`, `hash_password()`, `save_settings()`, `new_session()`
- `set_admin()` L69 → `lockout_remaining()`, `password_ok()`, `record_failure()`, `admin_switch()`, `close_terminals()`, `admin_left()`

### `app/routes/settings.py`

- `settings()` L23 → `read_env_file()`, `display_name()`, `search_url()`, `selected_wallpaper_id()`, `wallpaper_options()`, `installed_apps()`, `device_info()`, `backups_info()`, `action_summary()`, `load_actions()`, +3
- `update_settings()` L51 → `widget_catalog()`, `valid_search_url()`, `wallpaper_path()`, `placements()`, `save_settings()`, `installed_apps()`, `collection_choices()`, `app_folders()`, `app_order()`

### `app/routes/tasks.py`

- `status()` L17 → `tasks_status()`
- `tasks()` L23 → `tasks_read()`
- `change()` L29 → `tasks_write()`

### `app/routes/terminal.py`

- `terminal()` L18 → `terminal_enabled()`, `terminal_sessions()`
- `open_terminal()` L23 → `terminal_enabled()`, `locate()`, `place_host()`, `write_private()`
- `connect()` L55 → `terminal_folder()`, `TerminalRelay`
- `close()` L75 → `terminal_folder()`, `terminal_append()`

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

- `main()` L41 → `cpu_usage()`, `load_settings()`, `save_settings()`, `Watcher`, `migrate_settings()`

### `app/static/app.js`

- `el()` L58
- `svg()` L71
- `api()` L90
- `motionOK()` L101
- `fadeBackground()` L106 → `motionOK()`, `coverLava()`
- `coverLava()` L195 → `el()`, `coverPalette()`
- `viewIn()` L266 → `motionOK()`
- `ghostOut()` L276 → `motionOK()`
- `favPress()` L293 → `favBusy()`, `motionOK()`, `favPop()`
- `favPop()` L306 → `motionOK()`, `el()`
- `monogram()` L396 → `hue()`, `initials()`
- `plateFor()` L403 → `el()`, `monogram()`
- `tile()` L417 → `ownTile()`, `plateFor()`, `el()`, `svg()`, `opensHere()`, `openApp()`, `setStatus()`
- `layout()` L486 → `geometry()`, `phoneLayout()`, `homeGroups()`, `gridKey()`, `draw()`
- `homeGroups()` L585 → `ownApps()`, `groupApps()`
- `draw()` L621 → `el()`, `setPageCount()`, `tile()`, `goToPage()`
- `setPageCount()` L650 → `el()`, `goToPage()`, `updatePager()`
- `goToPage()` L667 → `pageGlideStop()`, `updatePager()`
- `updatePager()` L675
- `pageShow()` L718
- `pageGlideStop()` L726
- `pageGlide()` L733 → `pageGlideStop()`, `pageShow()`, `goToPage()`
- `onPagesDown()` L781 → `arranging()`, `phoneLayout()`, `pageGlideStop()`, `pageUnrubber()`, `pageShow()`
- `appById()` L864
- `phoneLayout()` L916
- `bounce()` L918
- `fixedDockItem()` L928 → `el()`, `bounce()`, `toast()`
- `builtinDockItem()` L943 → `el()`, `bounce()`
- `pinnedDockItem()` L959 → `builtinDockItem()`, `el()`, `plateFor()`, `bounce()`, `opensHere()`, `openApp()`
- `buildDock()` L978 → `phoneLayout()`, `dockKeyFor()`, `el()`
- `setPinned()` L1020 → `toast()`, `api()`, `showLock()`, `buildDock()`
- `dockDims()` L1042 → `phoneLayout()`
- `toast()` L1110 → `ghostOut()`
- `openMenu()` L1125 → `el()`, `closeMenu()`
- `closeMenu()` L1150 → `ghostOut()`
- `openApp()` L1169 → `toast()`
- `menuFor()` L1201 → `openWindowFor()`, `closeItem()`, `newWindowItem()`, `windowKind()`, `menuForItem()`
- `menuForItem()` L1214 → `appById()`, `isPinned()`, `setPinned()`, `newWindowItem()`, `openApp()`, `collectionDialog()`, `toast()`
- `onPressStart()` L1274 → `arranging()`, `menuFor()`, `openMenu()`
- `onPressMove()` L1287 → `sortable()`, `closeMenu()`, `startArranging()`, `beginDrag()`
- `arranging()` L1326
- `clearMerge()` L1371
- `dropOnDock()` L1383 → `pinFor()`, `setPinned()`, `toast()`
- `onSortMove()` L1397 → `beginDrag()`, `overDock()`, `edgeTurn()`, `holdOver()`, `mergeZone()`, `clearMerge()`, `moveBefore()`
- `turnWhileDragging()` L1440 → `goToPage()`, `isOwnPage()`
- `dropAcrossPages()` L1457 → `collectionOrder()`, `appById()`, `placeApp()`
- `beginDrag()` L1463 → `closeMenu()`
- `onSortUp()` L1499 → `clearMerge()`, `dropOnDock()`, `overDock()`, `dropAcrossPages()`, `saveArrangement()`
- `placeApp()` L1532 → `api()`, `showLock()`, `toast()`, `layout()`, `refresh()`, `appById()`, `goToPage()`
- `collectionDialog()` L1557 → `el()`, `placeApp()`
- `saveArrangement()` L1590 → `collectionOrder()`, `api()`, `showLock()`, `toast()`, `buildDock()`, `layout()`, `gridKey()`, `homeGroups()`
- `closeSearch()` L1665
- `renderResults()` L1682 → `searchFilesSoon()`, `el()`, `plateFor()`, `svg()`, `computerName()`, `select()`, `runResult()`
- `runResult()` L1735 → `closeSearch()`, `openApp()`, `webSearch()`, `confirmLogout()`
- `startKeepAlive()` L1797 → `stopKeepAlive()`, `api()`, `showLock()`
- `showLock()` L1808 → `markTab()`, `stopKeepAlive()`, `stopRefresh()`, `stopArranging()`, `closeSearch()`, `closeMenu()`
- `unlock()` L1836 → `api()`, `markTab()`, `showDesktop()`
- `showDesktop()` L1879 → `refresh()`, `buildDock()`, `startRefresh()`, `startKeepAlive()`
- `refresh()` L1909 → `api()`, `showLock()`, `layout()`, `setStatus()`, `buildDock()`
- `startRefresh()` L1939 → `stopRefresh()`, `refresh()`
- … and 66 less-connected functions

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
- `bkSmallScreen()` L481
- `bkMeasureBox()` L485 → `bkSmallScreen()`
- `bkLayout()` L506 → `bkMeasureBox()`, `bkDirMark()`, `bkShow()`, `bkStart()`, `bkSections()`, `bkFlow()`
- `bkStart()` L532
- `bkSectionHtml()` L565 → `bkGet()`
- `bkFlowEl()` L574
- `bkPlace()` L581 → `bkFlowEl()`, `bkSectionHtml()`
- `bkFlow()` L598 → `bkPosSection()`, `bkPlace()`, `bkColumns()`, `bkColumnOf()`, `bkRecount()`, `bkShow()`, `bkStart()`, `bkFootUpdate()`, `bkPosNow()`
- `bkPosSection()` L647
- `bkTextNodes()` L663
- `bkColOfRect()` L674
- `bkColumnOf()` L680 → `bkPlace()`, `bkColOfRect()`, `bkTextNodes()`
- `bkOffsetOf()` L703 → `bkPlace()`, `bkTextNodes()`, `bkColOfRect()`
- `bkWhere()` L727
- `bkPosExact()` L734 → `bkWhere()`, `bkOffsetOf()`, `bkPosNow()`
- `bkPosNow()` L746 → `bkWhere()`
- `bkFace()` L763 → `bkPdfFace()`, `bkWhere()`, `bkFlowEl()`, `bkSectionHtml()`
- `bkPdfFace()` L788 → `bkPdfDraw()`
- `bkPdfDraw()` L801
- `bkShow()` L835 → `bkStart()`, `bkFace()`, `bkFootUpdate()`, `bkSaveSoon()`, `bkPdfDraw()`
- `bkCountText()` L856
- `bkFootUpdate()` L862 → `bkCountText()`
- `bkGo()` L874 → `bkStart()`, `bkShow()`, `bkTurn()`
- `bkTurn()` L886 → `bkCurlAuto()`, `bkSlideAuto()`
- `bkCurlStart()` L947 → `bkFace()`
- `bkCurlDraw()` L986 → `bkShade()`, `bkFold()`, `bkPoly()`
- `bkCurlAnimate()` L1023 → `bkCurlDraw()`
- `bkCurlAuto()` L1036 → `bkCurlStart()`, `bkCurlRetarget()`, `bkCurlDraw()`, `bkCurlAnimate()`, `bkCurlEnd()`
- `bkCurlEnd()` L1074 → `bkShow()`
- `bkSlideAuto()` L1082 → `bkFace()`, `bkShow()`
- `bkPointer()` L1103 → `bkMx()`, `bkCurlStart()`, `bkLocal()`, `bkCurlDraw()`, `bkSlideStart()`, `bkSlideMove()`, `bkTurn()`, `bkCurlAnimate()`, `bkCurlEnd()`, `bkSlideEnd()`, +1
- `bkGoTo()` L1284 → `bkGo()`, `bkPosSection()`, `bkColumnOf()`
- `bkFollow()` L1291 → `bkWhere()`, `bkGoTo()`
- `bkPdfText()` L1301 → `bkNoText()`, `bkGet()`, `bkPageText()`, `bkPost()`
- `bkSaveSoon()` L1384 → `bkPosExact()`, `bkSaveNow()`
- `bkSaveNow()` L1389 → `bkPosNow()`
- … and 19 less-connected functions

### `app/static/calendar.js`

- `CAL_HOUR()` L32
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
- `calKeepFocus()` L90
- `calBuild()` L103 → `calMidnight()`, `calGo()`, `calSetView()`, `calListsPop()`, `calNew()`, `calStep()`, `calPopClose()`, `calEdit()`, `calDelete()`, `calDraw()`
- `calTick()` L173 → `calNowLine()`, `calLoad()`, `calDraw()`, `calSameDay()`
- `calSave()` L194
- `calSetView()` L196 → `calSave()`, `calRender()`
- `calGo()` L203 → `calMidnight()`, `calRender()`
- `calStep()` L209 → `calView()`, `calAdd()`, `calSameDay()`, `calMidnight()`, `calRender()`
- `calLoad()` L221 → `calRange()`, `calYmd()`, `calZone()`, `calRender()`, `calNoteError()`, `calDraw()`, `calRenderSide()`
- `calColor()` L255
- `calCalendar()` L257
- `calEventColor()` L259 → `calCalendar()`, `calColor()`
- `calLong24()` L267
- `calLastDay()` L270 → `calMidnight()`
- `calRender()` L274 → `calView()`, `calRenderNote()`, `calRenderSide()`, `calRange()`, `calYmd()`, `calDraw()`
- `calDraw()` L291 → `calKeepFocus()`
- `calDrawNow()` L293 → `calView()`, `calTitle()`, `calPopClose()`, `calVisible()`, `calMonth()`, `calTimeGrid()`
- `calTitle()` L305 → `calLong()`, `calRange()`
- `calRenderSide()` L348 → `calKeepFocus()`
- `calRenderSideNow()` L350 → `calRenderSide()`, `calWeekStart()`, `calAdd()`, `calRange()`, `calLong()`, `calSameDay()`, `calView()`, `calGo()`, `calListsBox()`
- `calListsBox()` L380 → `calColor()`, `calSave()`, `calRenderSide()`, `calDraw()`
- `calListsPop()` L410 → `calPopClose()`, `calListsBox()`, `calPopOpen()`
- `calMonth()` L417 → `calRange()`, `calAdd()`, `calLong()`, `calYmd()`, `calSameDay()`, `calNew()`, `calCanEdit()`, `calDraw()`, `calRenderSide()`, `calGo()`, +7
- `calChip()` L520 → `calEventColor()`, `calTime()`, `calShowEvent()`, `calEventHooks()`, `calDayDrag()`
- `calAgenda()` L536 → `calAdd()`, `calLong()`, `calLong24()`, `calTime()`, `calEventColor()`, `calShowEvent()`
- `calTimeGrid()` L556 → `calRange()`, `CAL_HOUR()`, `calAdd()`, `calLong()`, `calSameDay()`, `calGo()`, `calSave()`, `calLong24()`, `calDays()`, `calLastDay()`, +10
- `calNowLine()` L680 → `calYmd()`, `CAL_HOUR()`, `calMidnight()`
- `calShowEvent()` L692 → `calEventColor()`, `calCalendar()`, `calLastDay()`, `calLong()`, `calSameDay()`, `calAdd()`, `calMidnight()`, `calTime()`, `calZone()`, `calRuleParse()`, +7
- `calPopOpen()` L749 → `calPopClose()`
- `calPopClose()` L771 → `calKeepFocus()`
- `calCanEdit()` L775
- `calMinutes()` L776
- `calWhen()` L782 → `calYmd()`
- `calFocus()` L787
- `calSend()` L789 → `calZone()`, `calLoad()`
- `calScope()` L801 → `calFocus()`
- `calEventHooks()` L819 → `calCanEdit()`, `calShowEvent()`, `calEdit()`, `calDelete()`
- `calColumnHooks()` L835 → `calCanEdit()`, `calNew()`, `calTime()`
- `calTimeDrag()` L883 → `calCanEdit()`, `calTime()`, `calShifted()`, `calDraw()`, `calCommit()`
- `calDayDrag()` L946 → `calCanEdit()`, `calFromYmd()`, `calAdd()`, `calRange()`, `calView()`, `calEventColor()`, `calYmd()`, `calDays()`, `calCommit()`, `calShifted()`
- `calCommit()` L1001 → `calScope()`, `calDraw()`, `calWhen()`, `calSend()`
- `calDelete()` L1013 → `calPopClose()`, `calScope()`, `calFocus()`, `calDraw()`, `calSend()`
- `calNew()` L1032 → `calCanEdit()`, `calMidnight()`, `calAdd()`, `calEditor()`, `calSameDay()`
- `calEdit()` L1048 → `calPopClose()`, `calEditor()`
- `calRuleParse()` L1056 → `calYmd()`
- `calRuleSentence()` L1099 → `calWdName()`, `calList()`, `calMonthName()`, `calFromYmd()`
- `calEditor()` L1122 → `calAdd()`, `calYmd()`, `calMinutes()`, `calRuleParse()`, `calRulePreset()`, `calFromYmd()`, `calRuleSentence()`, `calWdName()`, `calMonthName()`, `calCalendar()`, +10
- … and 13 less-connected functions

### `app/static/car.js`

- `carOn()` L35
- `setCar()` L37 → `carOn()`, `carShow()`
- `carLeave()` L55 → `setCar()`
- `carBuild()` L66 → `carLeave()`, `carPaging()`, `carSeekBar()`, `carLyricsMode()`, `carFull()`, `carMusicReady()`, `carPods()`, `carNavigate()`
- `carPaging()` L119
- `carShow()` L173 → `carBuild()`, `carUpdate()`, `carPlacesLoad()`, `carNextEvent()`
- `carDuration()` L186 → `carPods()`, `carMusicReady()`
- `carClock()` L191
- `carShowAt()` L196 → `carDuration()`, `carClock()`
- `carSeekBar()` L205 → `carDuration()`, `carShowAt()`, `carPods()`, `carUpdate()`
- `carPods()` L233
- `carMusicReady()` L234
- `carToggle()` L236 → `carPods()`, `carMusicReady()`
- `carUpdate()` L247 → `carOn()`, `carNextEvent()`, `carEventShow()`, `carPods()`, `carMusicReady()`, `carLyricsLoad()`, `carShowAt()`
- `carLyricsWanted()` L297
- `carLyricsLoad()` L299 → `carLyricsWanted()`, `carMusicReady()`, `carPods()`, `carLyricsDraw()`
- `carLyricsDraw()` L318 → `carPods()`, `carLyricsFollow()`
- `carLyricsFollow()` L331 → `carLyricsWanted()`
- `carLyricsMode()` L352 → `carGlide()`, `carLyricsLoad()`
- `carGlide()` L360
- `carFull()` L375 → `carMorph()`, `carLyricsLoad()`
- `carMorph()` L394 → `carLyricsFollow()`
- `carNextEvent()` L408 → `carEventShow()`
- `carEventShow()` L415
- `carPlacesClean()` L430
- `carPlaces()` L434 → `carPlacesClean()`
- `carPlacesLoad()` L436 → `carPlaces()`, `carPlacesClean()`, `carPlacesSave()`
- `carPlacesSave()` L447 → `carPlacesClean()`
- `carGo()` L456 → `carPlaces()`, `carPlacesSave()`
- `carPlacesChange()` L468 → `carPlaces()`, `carPlacesSave()`
- `carNavigate()` L477 → `carGo()`, `carNavigateDraw()`, `carPlacesLoad()`
- `carCorner()` L493
- `carNavigateDraw()` L499 → `carPlaces()`, `carCorner()`, `carPlacesChange()`, `carGo()`
- `carNameIt()` L535 → `carPlaces()`, `carPlacesChange()`, `carNavigateDraw()`, `carCorner()`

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
- `clRingEnd()` L630 → `clData()`, `clSave()`, `clSoundStop()`
- `clNotes()` L648
- `clWav()` L657 → `clNotes()`
- `clPlayer()` L680
- `clUnlock()` L689 → `clPlayer()`, `clWav()`
- `clSoundPlay()` L698 → `clSoundStop()`, `clPlayer()`, `clWav()`
- `clSoundStop()` L707

### `app/static/contacts.js`

- `ctDav()` L31
- `ctOnline()` L32 → `ctDav()`
- `ctGet()` L36
- `ctPost()` L43
- `openContacts()` L52 → `ctBuild()`, `ctLoad()`
- `toggleContacts()` L57 → `openContacts()`
- `closeContacts()` L58
- `ctBuild()` L60 → `ctLoadList()`, `ctShow()`
- `ctLoad()` L86 → `ctGet()`, `ctSource()`, `ctList()`, `ctOnline()`, `ctShow()`, `ctLoadList()`, `ctRender()`
- `ctLoadList()` L94 → `ctList()`, `ctOnline()`, `ctDav()`, `ctGet()`
- `ctAvatar()` L120
- `ctList()` L128 → `ctRows()`
- `ctRows()` L134 → `ctOnline()`, `ctAvatar()`, `ctShow()`
- `ctSource()` L156 → `ctDav()`, `ctShow()`
- `ctShow()` L163 → `ctList()`
- `ctRender()` L171 → `ctShow()`, `ctConnectPage()`, `ctOnline()`, `ctCardPage()`, `ctDav()`, `ctPersonPage()`, `ctCardEdit()`, `ctEditPage()`, `ctLoadList()`, `ctRows()`
- `ctPersonPage()` L202 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`, `ctAvatar()`
- `ctEditPage()` L294 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`
- `ctConnectPage()` L325 → `ctDav()`, `ctOnline()`, `ctPost()`, `ctLoad()`, `ctShow()`
- `ctTypeName()` L374
- `ctCardPage()` L376 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`, `ctTypeName()`, `ctAvatar()`
- `ctCardEdit()` L452 → `ctGet()`, `ctShow()`, `ctPost()`, `ctLoadList()`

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

### `app/static/documents.js`

- `docGet()` L33
- `docDate()` L40
- `docColor()` L41
- `openDocuments()` L45 → `docsBuild()`, `docsCheck()`
- `toggleDocuments()` L51 → `openDocuments()`
- `closeDocuments()` L53
- `docsBuild()` L55 → `docNav()`, `docRenderSide()`, `docShow()`, `docUpload()`, `docSendable()`, `docCopyLocal()`, `docUploadPaths()`
- `docsCheck()` L110 → `docGet()`, `docIndexMeta()`, `docRenderSide()`, `docRender()`
- `docIndexMeta()` L119
- `docSavePrefs()` L124
- `docRenderSide()` L128 → `docColor()`, `docShow()`, `docSavePrefs()`, `docCopyLocal()`, `docUploadPaths()`
- `docShow()` L176 → `docRender()`
- `docNav()` L188 → `docRender()`, `docRenderSide()`
- `docRender()` L200 → `docSetupPage()`, `docLocalDoc()`, `docDocView()`
- `docSetupPage()` L215 → `docShow()`
- `docTitleFor()` L237
- `docParams()` L247
- `docListView()` L258 → `docTitleFor()`, `docRender()`, `docSavePrefs()`, `docFilterChips()`, `docMore()`
- `docMore()` L280 → `docGet()`, `docParams()`, `docCard()`, `docRow()`
- `docFilterChips()` L294 → `docShow()`
- `docTagChips()` L311 → `docColor()`
- `docHighlights()` L323
- `docCard()` L339 → `docDate()`, `docTagChips()`, `docHighlights()`, `docShow()`
- `docRow()` L353 → `docHighlights()`, `docTagChips()`, `docDate()`, `docShow()`
- `docSendable()` L373
- `docUploadPaths()` L374 → `docsRefreshSoon()`
- `docCopyLocal()` L390
- `docReloadLocal()` L397 → `docGet()`, `docRenderSide()`, `docRender()`
- `docDownloadTo()` L405
- `docInfoToggle()` L419
- `docDocView()` L424 → `docGet()`, `docNav()`, `docShow()`, `docDownloadTo()`, `docColor()`, `docDate()`, `docInfoToggle()`
- `docUpload()` L485 → `docsRefreshSoon()`
- `docsRefreshSoon()` L509 → `docGet()`, `docIndexMeta()`, `docRenderSide()`, `docRender()`
- `docLocalNote()` L524 → `docShow()`
- `docLocalName()` L539
- `docLocalList()` L541 → `docLocalName()`, `docRender()`, `docSavePrefs()`, `docLocalNote()`, `docShow()`
- `docLocalDoc()` L570 → `docNav()`, `docShow()`, `docDownloadTo()`, `docLocalName()`, `docLocalNote()`, `docInfoToggle()`

### `app/static/drawer.js`

- `drawerOpen()` L9
- `toggleDrawer()` L11 → `closeDrawer()`, `drawerOpen()`, `openDrawer()`
- `openDrawer()` L16 → `renderDrawer()`
- `closeDrawer()` L30 → `drawerOpen()`
- `drawerMatches()` L38
- `builtIns()` L71
- `builtInTile()` L73 → `closeDrawer()`
- `renderLibrary()` L92 → `builtIns()`, `closeDrawer()`
- `renderDrawer()` L124 → `renderLibrary()`, `drawerMatches()`, `builtIns()`

### `app/static/files.js`

- `hostPath()` L26
- `copyLocationItem()` L31 → `hostPath()`
- `makeFileWin()` L43 → `wireFiles()`, `filesNav()`
- `filesHere()` L54
- `filesWent()` L55
- `filesNav()` L60 → `filesHere()`, `showTrash()`, `showFolder()`
- `frontFiles()` L68 → `mainFiles()`
- `fileWinOf()` L69
- `join()` L90
- `parentOf()` L91
- `placeOf()` L92
- `fileUrl()` L93
- `when()` L95
- `filesHome()` L108
- `toggleFiles()` L109 → `filesHome()`, `openFiles()`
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
- `filesSort()` L410
- `sortEntries()` L414 → `filesSort()`, `byName()`, `extOf()`
- `setFilesSort()` L422 → `filesSort()`, `renderFiles()`
- `renderTools()` L427 → `filesSort()`
- `entryKeys()` L448 → `pickedPaths()`, `deletePaths()`, `renamePath()`, `clip()`, `clipPaths()`, `pickable()`, `setPicked()`, `entryMenu()`
- `pickable()` L480
- `pickedPaths()` L481
- `setPicked()` L483
- `pickRow()` L488 → `setPicked()`, `pickable()`
- `manyMenu()` L507 → `downloadManyItem()`, `tsSendable()`, `tsSendItem()`, `clipPaths()`, `deletePaths()`
- `entryMenu()` L579 → `openEntry()`, `newFilesWindow()`, `editFile()`, `downloadFile()`, `downloadFolder()`, `shareFile()`, `unshareFile()`, `tsSendable()`, `tsSendItem()`, `clip()`, +3
- `openEntry()` L605 → `filesOpen()`, `frontFiles()`, `openFiles()`, `showFolder()`, `viewFile()`, `downloadFile()`
- `downloadFile()` L619 → `fileUrl()`
- `unshareFile()` L658 → `filesPost()`, `refreshFiles()`
- `nameDialog()` L700
- `rootOk()` L721 → `placeOf()`
- `filesPost()` L733
- `newFolder()` L759 → `rootOk()`, `nameDialog()`, `filesPost()`, `refreshFiles()`
- `newTextFile()` L765 → `rootOk()`, `nameDialog()`, `filesPost()`, `join()`, `refreshFiles()`
- `renamePath()` L775 → `rootOk()`, `nameDialog()`, `filesPost()`, `refreshFiles()`
- `deletePaths()` L781 → `rootOk()`, `filesPost()`, `refreshFiles()`
- `refreshFiles()` L792 → `showFolder()`
- `clip()` L799 → `renderTools()`
- `clipPaths()` L805 → `clip()`, `renderTools()`
- `paste()` L812 → `rootOk()`, `filesPost()`, `watchTask()`, `refreshFiles()`
- `watchTask()` L825 → `pollTasks()`
- `copyInto()` L870 → `filesPost()`, `watchTask()`, `refreshFiles()`
- `uploadFiles()` L878 → `placeOf()`, `showFolder()`
- `showTrash()` L907 → `filesHere()`, `filesWent()`, `renderFiles()`
- `renderTrash()` L921 → `rootOk()`, `filesPost()`, `fromLabel()`, `showTrash()`, `when()`
- `fileDropTarget()` L981 → `fileWinOf()`, `appDropTarget()`
- `fileUp()` L1022 → `fileDropTarget()`, `deletePaths()`, `parentOf()`, `rootOk()`, `filesPost()`, `watchTask()`, `fromLabel()`, `refreshFiles()`
- `wireFiles()` L1053 → `closeFiles()`, `setFilesSort()`, `filesSort()`, `newFolder()`, `newTextFile()`, `paste()`, `copyInto()`, `uploadFrom()`, `tsItem()`, `dragBox()`, +10
- … and 31 less-connected functions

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
- `gaChange()` L875
- `gaFavorite()` L886 → `gaChange()`, `gaGone()`
- `gaArchive()` L899 → `gaChange()`, `gaGone()`
- `gaTrash()` L905 → `gaChange()`, `gaGone()`
- `gaGone()` L913 → `gaNeighbor()`, `gaShowAsset()`, `gaCloseViewer()`, `gaDrawBucket()`
- `gaAddToAlbum()` L931 → `gaGet()`, `gaThumb()`, `gaChange()`
- `gaMapView()` L973 → `gaGet()`, `gaMercator()`
- `draw()` L1008 → `gaTileUrl()`, `gaThumb()`, `openCluster()`, `fit()`
- `openCluster()` L1091 → `fit()`, `gaThumb()`, `gaOpen()`
- `gaLocalPhotos()` L1203 → `gaLocalNote()`, `gaEstimate()`, `gaMonthLabel()`, `gaHideBucket()`, `gaShowBucket()`
- `gaShowFile()` L1237 → `gaDayLabel()`, `gaLocal()`, `gaNeighbor()`
- … and 14 less-connected functions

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

### `app/static/keyboard.js`

- `topLayer()` L43
- `visible()` L53
- `focusables()` L62
- `focusItem()` L67
- `focusStart()` L76 → `focusables()`, `focusItem()`
- `center()` L92
- `nearest()` L95 → `center()`
- `turnPage()` L118 → `topLayer()`
- `pageAcross()` L126 → `focusItem()`
- `moveFocus()` L142 → `topLayer()`, `focusables()`, `focusStart()`, `nearest()`, `center()`, `pageAcross()`, `focusItem()`
- `moveArranged()` L159
- `menuForFocused()` L179
- `keyboardHelp()` L190
- `typing()` L204
- `caretAtStart()` L211

### `app/static/luna.js`

- `mdIsNote()` L25
- `mdNoteName()` L26
- `mdFolderOf()` L27
- `mdFull()` L28
- `mdSetting()` L29
- `mdTab()` L30
- `mdResolve()` L39 → `mdFolderOf()`, `mdNorm()`
- `mdLinkTo()` L62 → `mdSetting()`, `mdFolderOf()`, `mdRelative()`, `mdNoteName()`
- `openLuna()` L87 → `mdBuild()`, `mdWelcome()`, `mdLoadVault()`, `mdOpen()`, `mdRel()`
- `mdLoadVault()` L102 → `mdSaveAll()`, `mdIndex()`, `mdFolderThere()`, `mdNewTab()`, `mdApplyLook()`, `mdDrawAll()`, `mdTab()`, `mdLoadTab()`, `mdRefreshIndex()`
- `mdRefreshIndex()` L131 → `mdIndex()`, `mdLoadTab()`, `mdRenderSide()`, `mdRenderRight()`, `mdTab()`, `mdFolderSig()`, `mdRenderMain()`
- `mdIndex()` L150 → `mdIsNote()`, `mdResolve()`
- `mdBuild()` L246 → `mdPane()`, `mdOpenGraph()`, `mdSwitcher()`, `mdNewNote()`, `mdDailyNote()`, `mdToggleRight()`, `mdTab()`, `mdFilesFrom()`, `mdPasteFiles()`, `mdFocus()`
- `mdKeys()` L297 → `mdFocus()`, `mdSwitcher()`, `mdSave()`, `mdTab()`, `mdSetMode()`, `mdOpenGraph()`, `mdPane()`
- `mdDrawAll()` L334 → `mdRenderSide()`, `mdRenderTabs()`, `mdRenderMain()`, `mdRenderRight()`
- `mdRenderSide()` L343 → `mdVaultMenu()`, `mdNewNote()`, `mdNewFolder()`, `mdTree()`, `mdSearchPane()`, `mdTagsPane()`
- `mdTree()` L366 → `mdFolderOf()`, `mdTab()`, `mdFolderMenu()`, `mdDragRow()`, `mdIsNote()`, `mdNoteName()`, `mdOpen()`, `mdFileMenu()`, `mdMoveInto()`
- `mdMoveInto()` L428 → `mdFolderOf()`, `mdRename()`
- `mdFileMenu()` L433 → `mdOpen()`, `mdRenameDialog()`, `mdMoveDialog()`, `mdDelete()`, `mdFull()`, `mdIsNote()`, `mdFolderOf()`
- `mdFolderMenu()` L445 → `mdOpenFolder()`, `mdNewFolder()`, `mdNewNote()`, `mdDelete()`, `mdRenameDialog()`, `mdFull()`
- `mdSearchFor()` L508 → `mdPane()`
- `mdNewTab()` L515
- `mdOpen()` L522 → `mdIsNote()`, `mdNewTab()`, `mdTab()`, `mdSave()`, `mdWent()`, `mdActivate()`
- `mdNav()` L557 → `mdTab()`, `mdLocThere()`, `mdSave()`, `mdNewTab()`, `mdLoc()`, `mdActivate()`
- `mdActivate()` L575 → `mdKeepTabs()`, `mdTab()`, `mdRenderTabs()`, `mdRenderSide()`, `mdLoadTab()`, `mdRenderMain()`, `mdRenderRight()`
- `mdCloseTab()` L593 → `mdSave()`, `mdKeepTabs()`, `mdDrawAll()`, `mdTab()`, `mdLoadTab()`
- `mdRenderTabs()` L604 → `mdTabName()`, `mdCloseTab()`
- `mdLoadTab()` L624 → `mdFull()`, `mdRenderMain()`, `mdRenderRight()`, `mdRenderTabs()`, `mdTab()`
- `mdRenderMain()` L639 → `mdTab()`, `mdNewNote()`, `mdSwitcher()`, `mdGraphView()`, `mdFolderView()`, `mdFileView()`, `mdBaseView()`, `mdNoteView()`
- `mdNoteView()` L659 → `mdNoteName()`, `mdFolderOf()`, `mdRename()`, `mdSetMode()`, `mdNoteMenu()`, `mdCrumbs()`, `mdLiveNote()`, `mdCtx()`, `mdDirty()`, `mdWireEditor()`, +5
- `mdLiveNote()` L734 → `mdDirty()`, `mdCtx()`, `mdWireEditor()`, `mdSave()`, `mdOpensAtEnd()`, `mdNoteDrops()`
- `mdWireEditor()` L764 → `mdComplete()`, `mdSourceKeys()`, `mdPasteFiles()`
- `mdNoteMenu()` L838 → `mdFocus()`, `mdMoveDialog()`, `mdRenameDialog()`, `mdSetting()`, `mdInsertTemplate()`, `mdOpenGraph()`, `mdLinkTo()`, `mdNoteName()`, `mdFull()`, `mdFolderOf()`, +1
- `mdCtx()` L854 → `mdSetting()`, `mdResolve()`, `mdFollow()`, `mdSearchFor()`, `mdDirty()`, `mdVaultEmbed()`, `mdFull()`, `mdBaseCtx()`
- `mdFollow()` L879 → `mdScrollToHeading()`, `mdIsNote()`, `mdCreate()`, `mdOpen()`
- `mdEmbedTools()` L901 → `mdOpen()`, `mdFull()`, `mdTab()`, `mdUnembed()`, `mdRefreshIndex()`
- `mdUnembed()` L939 → `mdTab()`, `mdEmbedBlock()`, `mdDirty()`, `mdRenderMain()`
- `mdVaultEmbed()` L1090 → `mdResolve()`, `mdFull()`, `mdEmbedTools()`, `mdPdfDrawn()`, `mdPdfPages()`, `mdBaseCtx()`, `mdText()`, `mdNoteName()`, `mdIsNote()`, `mdOpen()`
- `mdCrumbs()` L1160 → `mdFolderOf()`, `mdFolderNote()`, `mdFileHome()`, `mdUpNote()`, `mdNoteName()`, `mdNav()`, `mdOpen()`, `mdOpenFolder()`
- `mdOpenFolder()` L1225 → `mdNewTab()`, `mdTab()`, `mdSave()`, `mdWent()`, `mdActivate()`
- `mdFolderView()` L1259 → `mdTabName()`, `mdFolderOf()`, `mdFolderMenu()`, `mdNewFolder()`, `mdNewNote()`, `mdFolderThere()`, `mdFolderItems()`, `mdFolderSig()`, `mdCrumbs()`, `mdOpen()`, +6
- `mdCompleteDraw()` L1405 → `mdFolderOf()`, `mdNoteName()`, `mdCompletePick()`
- `mdCompletePick()` L1425 → `mdLinkTo()`, `mdNoteName()`, `mdCompleteClose()`
- `mdPasteFiles()` L1460 → `mdAttachmentDir()`, `mdFull()`, `mdLineEnd()`, `mdFileName()`, `mdUpload()`, `mdLinkTo()`, `mdDirty()`, `mdRenderMain()`, `mdRefreshIndex()`
- `mdDirty()` L1555 → `mdRenderTabs()`, `mdSave()`
- `mdSave()` L1564 → `mdFull()`, `mdNoteName()`, `mdLoadTab()`, `mdCreate()`, `mdRenderTabs()`, `mdTab()`
- `mdCreate()` L1602 → `mdFull()`, `mdIndex()`, `mdRenderSide()`, `mdRefreshIndex()`
- `mdNewNote()` L1615 → `mdNewNoteDir()`, `mdTab()`, `mdCreate()`, `mdOpen()`
- `mdNewFolder()` L1634 → `mdFull()`, `mdRefreshIndex()`
- `mdRename()` L1646 → `mdSetting()`, `mdSave()`, `mdPost()`, `mdRefreshIndex()`, `mdKeepTabs()`, `mdDrawAll()`, `mdTab()`, `mdLoadTab()`
- `mdRenameDialog()` L1672 → `mdIsNote()`, `mdNoteName()`, `mdFolderOf()`, `mdRename()`
- `mdDelete()` L1696 → `mdFull()`, `mdKeepTabs()`, `mdRefreshIndex()`, `mdDrawAll()`
- `mdRenderRight()` L1708 → `mdTab()`, `mdIsNote()`, `mdNoteName()`, `mdOpen()`, `mdFollow()`, `mdCaretToLine()`, `mdScrollToHeading()`, `mdSearchFor()`
- `mdSwitcher()` L1746 → `mdNoteName()`, `mdFolderOf()`, `mdNewNoteDir()`, `mdTab()`, `mdCreate()`, `mdOpen()`
- `mdDailyNote()` L1800 → `mdSetting()`, `mdDate()`, `mdOpen()`, `mdFill()`, `mdNoteName()`, `mdText()`, `mdCreate()`
- `mdInsertTemplate()` L1820 → `mdSetting()`, `mdFolderOf()`, `mdNoteName()`, `mdFill()`, `mdText()`, `mdDirty()`, `mdRenderMain()`
- `mdOpenGraph()` L1842 → `mdNewTab()`, `mdActivate()`
- `mdGraphView()` L1854 → `mdSetting()`, `mdGraphData()`, `mdOpen()`, `mdSearchFor()`
- `mdBaseView()` L1906 → `mdBaseCtx()`, `mdSetMode()`, `mdDirty()`, `mdSave()`, `mdCrumbs()`
- `mdBaseCtx()` L1920 → `mdFolderOf()`, `mdNoteName()`, `mdOpen()`, `mdResolve()`, `mdFull()`
- … and 56 less-connected functions

### `app/static/markdown.js`

- `yamlParse()` L18
- `scalar()` L24 → `splitFlow()`
- `splitFlow()` L42
- `block()` L56
- `node()` L70 → `scalar()`, `block()`
- `mdFrontmatter()` L112 → `yamlParse()`
- `mdIndent()` L146
- `mdSlug()` L147
- `mdRender()` L151 → `mdFrontmatter()`, `mdProperties()`, `mdBlocks()`, `mdInline()`, `mdSlug()`
- `mdProperties()` L169 → `mdInline()`
- `mdBlocks()` L178 → `mdHtml()`, `mdInline()`, `mdSlug()`, `mdQuote()`, `mdCells()`, `mdList()`, `mdSoloEmbed()`
- `mdShowable()` L300
- `mdSoloEmbed()` L301 → `mdShowable()`
- `mdCells()` L312
- `mdQuote()` L329 → `mdInline()`
- `mdList()` L345 → `mdIndent()`, `startsLikeBlock()`, `mdInline()`
- `startsLikeBlock()` L388
- `mdInline()` L425
- `mdLink()` L464 → `mdInline()`
- `mdEmbed()` L482 → `mdLink()`
- `mdHtml()` L523 → `mdHtmlNodes()`
- `mdHtmlNodes()` L528 → `mdHtmlElement()`
- `mdHtmlElement()` L548 → `mdHtmlStyle()`, `mdHtmlSrc()`
- `mdHtmlSrc()` L592
- `mdHtmlStyle()` L602
- `mdInlineHtml()` L615 → `mdHtmlElement()`, `mdInline()`

### `app/static/mdbases.js`

- `mdBase()` L15 → `baseRows()`, `baseCards()`, `baseTable()`
- `baseRows()` L39 → `baseFile()`, `baseFilter()`, `baseValue()`, `baseCompare()`
- `baseFile()` L64
- `baseFilter()` L75 → `baseEval()`, `baseTruthy()`
- `baseTruthy()` L87
- `baseCompare()` L89
- `baseValue()` L98 → `baseEval()`
- `baseTokens()` L104
- `baseEval()` L117 → `baseTokens()`, `baseCall()`, `baseMethod()`, `baseResolve()`, `baseProp()`, `baseTruthy()`, `baseArith()`, `baseCompare()`, `baseDateish()`
- `baseResolve()` L207 → `baseProp()`
- `baseProp()` L224
- `baseMethod()` L231 → `baseResolve()`
- `baseCall()` L256 → `baseResolve()`, `baseTruthy()`, `baseDateish()`
- `baseDuration()` L273
- `baseDateish()` L280
- `baseArith()` L287 → `baseDateish()`, `baseDuration()`
- `baseColumns()` L297
- `baseLabel()` L304
- `baseCell()` L311 → `baseValue()`
- `baseTable()` L327 → `baseColumns()`, `baseLabel()`, `baseCell()`
- `baseCards()` L334 → `baseColumns()`, `baseValue()`, `baseCell()`, `baseLabel()`

### `app/static/mdflow.js`

- `mdLiveCRLF()` L21
- `mdFlow()` L24 → `mdFlowMake()`
- `mdFlowStop()` L32
- `mdFlowOf()` L39
- `mfParts()` L50
- `mfLineKind()` L94
- `mfMk()` L108
- `mfTxt()` L109
- `mfTok()` L110
- `mfInline()` L118 → `mfTxt()`, `mfMk()`, `mfTok()`
- `mfLine()` L159 → `mfLineKind()`, `mfMk()`, `mfInline()`
- `mdFlowMake()` L182
- `plan()` L206 → `mfParts()`, `mfLine()`, `widget()`
- `widget()` L220
- `draw()` L231 → `plan()`
- `posOf()` L261
- `selection()` L280 → `posOf()`
- `domPoint()` L291
- `setCaret()` L308 → `activate()`, `domPoint()`
- `activate()` L319
- `follow()` L339 → `activate()`, `selection()`
- `setText()` L348 → `selection()`, `draw()`, `setCaret()`
- `change()` L365 → `setText()`
- `back()` L370 → `selection()`, `setText()`
- `.load()` L566 → `mdLiveCRLF()`
- `.stop()` L575

### `app/static/mdgraph.js`

- `mdGraph()` L10 → `groupTest()`
- `tick()` L48
- `fit()` L84
- `draw()` L100
- `frame()` L144 → `tick()`, `fit()`, `draw()`
- `nodeAt()` L154
- `groupTest()` L216

### `app/static/mdinsert.js`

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

### `app/static/menubar.js`

- `dndOn()` L30
- `mbButton()` L53
- `mbBuild()` L61 → `mbBar()`, `mbTick()`, `mbUpdate()`, `mbLyricsShow()`, `mbScreens()`
- `mbBar()` L72 → `mbButton()`, `mbLogoItems()`, `mbMenu()`, `mbAppItems()`, `mbWindowItems()`, `mbGoItems()`, `mbLyricsBox()`, `mbCloseAll()`, `ccToggle()`, `ncToggle()`
- `mbScreens()` L91 → `mbTick()`, `mbUpdate()`, `mbLyricsShow()`, `mbBar()`
- `mbTick()` L110
- `mbUpdate()` L127 → `ncOpen()`
- `landRail()` L143 → `mbTick()`, `mbUpdate()`, `landMenu()`, `mbLogoItems()`, `ccClose()`, `ncToggle()`, `mbCloseAll()`, `ccToggle()`, `ncClose()`
- `landMenu()` L163 → `ccClose()`, `ncClose()`
- `mbLyricsOn()` L177
- `mbLyricsBox()` L179 → `mbCloseAll()`
- `mbLyricsLoad()` L186 → `mbLyricsShow()`
- `mbLyricsShow()` L201 → `mbLyricsOn()`
- `setMenuLyrics()` L226 → `mbLyricsShow()`
- `mbMenu()` L234 → `ccClose()`, `ncClose()`
- `mbCloseAll()` L245 → `ccClose()`, `ncClose()`
- `mbLogoItems()` L251
- `mbAppItems()` L264
- `mbWindowItems()` L278
- `mbGoItems()` L287
- `mbScreenOf()` L298
- `ccOpen()` L303
- `ccClose()` L304 → `ccOpen()`
- `ccToggle()` L311 → `ccClose()`, `ccOpen()`, `ncClose()`, `mbScreenOf()`, `ccRender()`
- `ccRow()` L329
- `ccTile()` L335
- `ccSlider()` L344
- `ccRender()` L353 → `ccNowPlaying()`, `ccRow()`, `ccClose()`, `ccTile()`, `dndOn()`, `ccSlider()`, `ccSystem()`
- `ccNowPlaying()` L387 → `ccPodcastPlaying()`, `ccClose()`
- `ccPodcastPlaying()` L408 → `ccClose()`
- `ccSystem()` L424 → `ccClose()`
- `ncOpen()` L438
- `ncClose()` L439 → `ncOpen()`, `mbUpdate()`
- `ncToggle()` L448 → `ncClose()`, `ncOpen()`, `ccClose()`, `mbScreenOf()`, `ncRender()`, `mbUpdate()`
- `ncClear()` L479 → `ncRender()`
- `ncCard()` L488 → `ncClear()`, `ncClose()`
- `ncRender()` L502 → `ncCard()`, `ncWidgets()`
- `ncWidgets()` L531 → `ncClose()`
- `mbWidgetsUpdate()` L555 → `ncOpen()`, `ccOpen()`, `ccSystem()`

### `app/static/music.js`

- `muSong()` L59
- `muIsStation()` L60
- `muNorm()` L61
- `muArtists()` L62
- `muCurrent()` L63
- `muCount()` L83
- `musicLoad()` L96 → `musicMessage()`, `musicIndex()`, `musicLoadStations()`, `musicSync()`, `musicRestore()`, `musicRenderSide()`, `musicRender()`
- `musicBuild()` L197 → `musicSearchBox()`, `musicBar()`, `musicMiniView()`, `miniRestore()`, `musicRenderSide()`, `musicMessage()`, `musicBarUpdate()`
- `musicRenderSide()` L256 → `musicShow()`, `musicListMenu()`, `musicDropOn()`, `musicNewList()`
- `musicShow()` L287 → `musicSetPanel()`, `musicRender()`
- `musicRender()` L315 → `musicAlbumView()`, `musicPlaylistView()`, `musicMarkPlaying()`
- `musicGo()` L337 → `musicShow()`
- `musicAlbumKey()` L338 → `muNorm()`
- `musicArt()` L342 → `muSong()`, `musicStationArt()`, `muCover()`
- `musicIconButton()` L360
- `musicHead()` L366
- `musicPlayButtons()` L371 → `musicButton()`, `musicPlayList()`, `musicRadio()`
- `musicAlbumCard()` L392 → `musicCard()`, `musicArt()`, `musicGo()`, `musicPlayList()`, `musicIdsMenu()`
- `musicArtistCard()` L400 → `muSong()`, `musicCard()`, `muCount()`, `musicArt()`, `musicGo()`, `musicPlayList()`, `musicIdsMenu()`
- `musicListArt()` L409 → `musicAlbumKey()`, `muSong()`, `musicArt()`
- `musicListCard()` L416 → `musicCard()`, `muCount()`, `musicListArt()`, `musicGo()`, `musicListMenu()`, `musicPlayList()`
- `musicTable()` L480 → `musicRow()`, `musicVirtual()`, `musicTableEvents()`
- `musicRow()` L493 → `muSong()`, `muNorm()`, `muCount()`, `musicAlbumKey()`, `musicArt()`, `muArtists()`, `musicFavButton()`, `muTime()`
- `musicTableEvents()` L509 → `musicPlayList()`, `musicToggleFavorite()`, `musicGo()`, `musicIdsMenu()`, `musicReorder()`
- `musicSongsView()` L563 → `musicRender()`, `musicSorted()`, `musicSave()`, `muCount()`, `muLength()`, `musicHead()`, `musicPlayButtons()`, `musicTable()`
- `musicToggleFavorite()` L618 → `musicFavButtonsFor()`, `musicMarkFavorites()`, `muSong()`
- `musicFavoritesView()` L647 → `musicSorted()`, `musicHead()`, `musicSave()`, `muCount()`, `muLength()`, `musicPlayButtons()`, `musicTable()`
- `musicAlbumView()` L720 → `muSong()`, `muNorm()`, `musicGo()`, `musicIconButton()`, `musicIdsMenu()`, `musicArt()`, `muCount()`, `muLength()`, `musicPlayButtons()`, `musicDiscs()`, +1
- `musicArtistsView()` L746 → `musicVirtual()`, `musicArt()`, `muSong()`, `muCount()`, `musicGo()`, `musicIdsMenu()`, `musicHead()`
- `musicArtistView()` L771 → `muSong()`, `musicAlbumKey()`, `musicSorted()`, `musicArt()`, `muCount()`, `musicPlayButtons()`, `musicTable()`, `musicRender()`
- `musicPlaylistView()` L809 → `musicIconButton()`, `musicListMenu()`, `musicRenameList()`, `musicListArt()`, `muCount()`, `muLength()`, `musicPlayButtons()`, `musicTable()`
- `musicSaveList()` L823 → `musicRenderSide()`
- `musicListMenu()` L876 → `musicPlayList()`, `musicAddToQueue()`, `musicPlayNext()`, `musicRadio()`, `musicDeleteList()`, `musicRenameList()`
- `musicIdsMenu()` L936 → `muSong()`, `musicPlayNext()`, `musicAddToQueue()`, `musicRadio()`, `musicPickList()`, `musicToggleFavorite()`, `musicRender()`, `musicSaveList()`, `musicAlbumKey()`, `musicGo()`, +1
- `musicHomeView()` L1021 → `musicStations()`, `muCount()`, `musicHead()`, `musicButton()`, `musicRadio()`, `musicNavidromeNote()`, `musicAlbumCard()`, `musicListCard()`, `musicNetCard()`, `musicRecent()`, +2
- `musicSearchView()` L1115 → `muNorm()`, `musicHomeView()`, `musicHead()`, `muCount()`, `musicShelf()`, `musicTable()`
- `musicRadio()` L1201 → `musicRadioPick()`, `musicPlayList()`
- `musicPlayList()` L1217 → `muSong()`, `muShuffled()`, `musicNoteList()`, `musicStart()`
- `musicStart()` L1241 → `muCurrent()`, `musicHlsStop()`, `musicNowPlaying()`, `muSong()`, `muUrl()`, `muIsStation()`, `musicSendList()`, `musicStationWatch()`, `musicRadioMore()`, `musicSaveSoon()`
- `musicNext()` L1284 → `musicStart()`, `musicRadioMore()`, `musicBarUpdate()`
- `musicPlayNext()` L1302 → `muSong()`, `muCurrent()`, `musicPlayList()`, `musicRenderPanel()`, `musicSaveSoon()`
- `musicAddToQueue()` L1314 → `muSong()`, `muCurrent()`, `musicPlayList()`, `musicRenderPanel()`, `musicSaveSoon()`
- `musicSetShuffle()` L1327 → `muCurrent()`, `muShuffled()`, `musicBarUpdate()`, `musicRenderPanel()`, `musicSaveSoon()`
- `musicNowPlaying()` L1354 → `muCurrent()`, `muSong()`, `musicBarUpdate()`, `musicMarkPlaying()`, `musicRenderPanel()`, `musicMediaNext()`, `musicLyricsLoad()`, `muArtists()`, `muCover()`
- `musicBar()` L1380 → `muTime()`, `musicSaveSoon()`, `muCurrent()`, `muSong()`, `muNorm()`, `musicGo()`, `musicAlbumKey()`, `musicSetPanel()`, `musicIconButton()`, `musicToggleFavorite()`, +4
- `musicBarUpdate()` L1423 → `muCurrent()`, `muSong()`, `muArtists()`, `musicArt()`, `musicFavState()`, `musicBarTime()`, `musicMiniUpdate()`
- `musicBarTime()` L1457 → `muCurrent()`, `muSong()`, `muTime()`, `muIsStation()`, `musicMiniTime()`
- `musicMiniView()` L1476 → `muTime()`, `musicIconButton()`, `musicMini()`, `musicSaveSoon()`, `muCurrent()`, `musicToggleFavorite()`, `musicSetShuffle()`, `musicNext()`, `muVolumeSettable()`, `musicBarUpdate()`, +2
- `musicMini()` L1540 → `miniSwitch()`, `muCurrent()`, `musicLyricsLoad()`, `musicMiniUpdate()`
- `musicMiniUpdate()` L1619 → `muCurrent()`, `muSong()`, `musicArt()`, `muCover()`, `muArtists()`, `musicFavState()`, `musicMiniTime()`
- `musicMiniTime()` L1655 → `muCurrent()`, `muSong()`, `muTime()`, `muIsStation()`
- `musicSetPanel()` L1691 → `muCurrent()`, `musicLyricsLoad()`, `musicBarUpdate()`, `musicSaveSoon()`
- `musicRenderPanel()` L1701 → `musicMediaNext()`, `musicIconButton()`, `musicSetPanel()`, `musicLyricsBody()`, `musicLyricsFollow()`
- `musicQueueBody()` L1716 → `muCurrent()`, `muSong()`, `muArtists()`, `musicArt()`, `musicIconButton()`, `musicQueueRemove()`, `musicStart()`, `musicRenderPanel()`, `musicSaveSoon()`
- `musicLyricsLoad()` L1788 → `musicRenderPanel()`, `muSong()`, `musicParseLyrics()`, `musicMiniTime()`
- `musicLogosWatch()` L1940 → `musicSetStations()`, `musicRender()`, `muCurrent()`, `muIsStation()`, `musicNowPlaying()`
- `musicNetCard()` L2003 → `muCurrent()`, `musicCard()`, `musicStationArt()`, `muSong()`, `musicNetMenu()`, `musicPlayStation()`
- `musicStationsPost()` L2020 → `musicSetStations()`, `musicRender()`, `musicLogosWatch()`
- `musicStationRemove()` L2050 → `muCurrent()`, `musicHlsStop()`, `musicStationsPost()`, `musicNowPlaying()`, `musicSaveSoon()`
- `musicSaveSoon()` L2201
- … and 82 less-connected functions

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

### `app/static/notifications.js`

- `ago()` L23
- `notesOpen()` L32
- `loadNotes()` L34 → `notesOpen()`, `renderNotes()`
- `startNotes()` L55 → `stopNotes()`, `loadNotes()`
- `stopNotes()` L61 → `closeNotes()`
- `openTarget()` L67
- `renderNotes()` L74 → `ago()`, `closeNotes()`, `openTarget()`
- `openNotes()` L94 → `loadNotes()`, `renderNotes()`
- `closeNotes()` L106 → `notesOpen()`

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

### `app/static/screens.js`

- `screensWanted()` L22
- `workspacesEach()` L24 → `screenRects()`
- `screenRects()` L28 → `screensWanted()`, `scrSplit()`, `scrFromApi()`, `scrGuess()`
- `scrSplit()` L45
- `scrFromApi()` L61
- `scrGuess()` L78 → `scrSplit()`
- `screenAt()` L86 → `screenRects()`
- `screenOf()` L97 → `screenAt()`, `screenRects()`
- `screenBeside()` L110 → `screenRects()`
- `scrFocusOn()` L127
- `screenFocused()` L128 → `screenRects()`
- `screenOfPointer()` L132 → `screenAt()`
- `screensChanged()` L138 → `screenRects()`, `scrGather()`, `scrWallpaper()`, `scrDocks()`
- `scrGather()` L157 → `screenRects()`
- `setScreens()` L169 → `screensAsk()`, `screensChanged()`
- `setWorkspaces()` L179 → `screensChanged()`
- `screensAsk()` L185
- `scrWallpaper()` L214 → `scrPaint()`
- `scrPaint()` L218 → `screenRects()`
- `scrDocks()` L240 → `screenRects()`, `scrDockCopy()`, `scrDockRefill()`
- `scrDockCopy()` L263 → `scrNodeAt()`, `scrPath()`
- `scrDockRefill()` L290
- `scrDockSync()` L303 → `scrDockRefill()`, `scrPath()`, `scrNodeAt()`
- `scrPath()` L329
- `scrNodeAt()` L337
- `scrDockFor()` L344
- `scrPin()` L350 → `screenRects()`

### `app/static/settings.js`

- `connectionState()` L78
- `connectionRow()` L90 → `closeSettings()`, `connectionState()`
- `icon()` L120
- `bytes()` L126
- `duration()` L138
- `lookup()` L148
- `loadCatalog()` L153
- `openSettings()` L163 → `loadCatalog()`, `loadSettings()`, `settingsFilter()`, `renderFilters()`, `renderRows()`, `refreshLive()`
- `closeSettings()` L184
- `markDockOpen()` L192 → `dockOpened()`
- `dockOpened()` L202
- `loadSettings()` L210 → `closeSettings()`, `renderSide()`
- `refreshLive()` L229 → `loadSettings()`
- `previewDesktop()` L240
- `previewTv()` L260 → `icon()`
- `previewCar()` L267 → `icon()`
- `renderSide()` L274 → `icon()`, `previewDesktop()`, `previewTv()`, `previewCar()`, `duration()`
- `forMode()` L345
- `categoryLabel()` L353
- `renderFilters()` L357 → `categoryLabel()`, `settingsFilter()`, `renderRows()`
- `settingsFilter()` L372
- `matches()` L387 → `forMode()`
- `renderRows()` L395 → `matches()`, `categoryLabel()`, `updateApplyBar()`
- `buildRow()` L410 → `renderSide()`, `wallpaperPicker()`, `configInput()`, `adminSwitch()`, `connectionRow()`, `maintSetupRow()`, `maintTaskRow()`, `runAction()`, `lookup()`, `icon()`
- `wallpaperPicker()` L545 → `renderSide()`
- `configInput()` L568 → `updateApplyBar()`
- `configRows()` L595
- `updateApplyBar()` L599 → `configRows()`
- `discardPending()` L605 → `renderRows()`
- `applyPending()` L610 → `configRows()`, `confirmDialog()`, `startAction()`, `renderRows()`
- `maintLoad()` L652
- `maintWhen()` L663
- `maintSetupRow()` L667 → `maintLoad()`
- `maintTaskRow()` L692 → `maintScheduleDialog()`, `maintLogs()`, `maintRun()`, `maintLoad()`, `maintWhen()`, `maintScheduleText()`, `maintWhenThere()`
- `ordinal()` L731
- `maintScheduleText()` L735 → `ordinal()`
- `maintWhenThere()` L742
- `maintScheduleDialog()` L751 → `ordinal()`, `confirmDialog()`, `maintScheduleText()`, `renderRows()`, `openModal()`
- `maintRun()` L819 → `confirmDialog()`, `maintLoad()`, `renderRows()`, `startAction()`
- `maintLogs()` L831 → `maintLoad()`, `openModal()`
- `runAction()` L855 → `confirmDialog()`, `startAction()`
- `startAction()` L865 → `jobDialog()`
- `adminSwitch()` L883 → `adminDialog()`, `setAdmin()`
- `setAdmin()` L890 → `showAdmin()`, `armAdmin()`
- `showAdmin()` L907 → `renderRows()`, `renderSide()`
- `armAdmin()` L927 → `noteAdmin()`
- `noteAdmin()` L931 → `showAdmin()`
- `adminDialog()` L939 → `setAdmin()`, `openModal()`
- `openModal()` L970 → `closeModal()`
- `closeModal()` L980
- `confirmDialog()` L991 → `openModal()`, `closeModal()`
- `passwordDialog()` L1006 → `openModal()`
- `jobDialog()` L1047 → `waitForRestart()`, `loadSettings()`, `openModal()`
- `waitForRestart()` L1102
- `settingsSearchResults()` L1121 → `forMode()`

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
- `sbPhotoInfo()` L559 → `setStandby()`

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
- `closeTasks()` L82
- `tkBuild()` L84 → `tkShow()`
- `tkCheck()` L115 → `tkGet()`, `tkLoadMeta()`, `tkProject()`, `tkShow()`
- `tkLoadMeta()` L126 → `tkGet()`, `tkRenderSide()`
- `tkSave()` L133
- `tkRenderNote()` L136
- `tkRenderSide()` L155 → `tkKeepFocus()`
- `tkRenderSideNow()` L157 → `tkColor()`, `tkShow()`, `tkProject()`, `tkProjectMenu()`, `tkDropOnProject()`
- `tkShow()` L190 → `tkSave()`, `tkRenderSide()`, `tkMode()`, `tkGet()`, `tkYmd()`, `tkZone()`, `tkRender()`
- `tkRender()` L228 → `tkKeepFocus()`
- `tkRenderNow()` L230 → `tkProject()`, `tkMode()`, `tkSetMode()`, `tkProjectMenu()`, `tkBoard()`, `tkList()`, `tkMarkSelected()`
- `tkSetMode()` L253 → `tkSave()`, `tkShow()`
- `tkList()` L262 → `tkAddRow()`, `tkYmd()`, `tkDue()`, `tkRow()`, `tkReorder()`, `tkShow()`
- `tkAddRow()` L308 → `tkSend()`, `tkShow()`
- `tkRow()` L327 → `tkToggleDone()`, `tkDue()`, `tkProject()`, `tkLabel()`, `tkLabelChip()`, `tkColor()`, `tkOpen()`, `tkTaskMenu()`
- `tkLabelChip()` L349 → `tkColor()`
- `tkToggleDone()` L357 → `tkSend()`, `tkShow()`, `tkDue()`
- `tkReorder()` L371 → `tkSend()`
- `tkBoard()` L404 → `tkRenameBucket()`, `tkBucketMenu()`, `tkCard()`, `tkAddRow()`, `tkDropColumn()`, `tkNewBucket()`
- `tkCard()` L423 → `tkDue()`, `tkLabel()`, `tkLabelChip()`, `tkColor()`, `tkOpen()`, `tkTaskMenu()`, `tkRender()`, `tkBoardCounts()`
- `tkBoardCounts()` L448
- `tkDropColumn()` L457 → `tkBoardCounts()`, `tkSend()`, `tkShow()`
- `tkDropOnProject()` L492 → `tkSend()`, `tkProject()`, `tkShow()`
- `tkTaskMenu()` L507 → `tkOpen()`, `tkToggleDone()`, `tkEndOf()`, `tkPatch()`, `tkDelete()`
- `tkEndOf()` L517
- `tkPatch()` L519 → `tkSend()`, `tkOpen()`, `tkShow()`
- `tkDelete()` L525 → `tkFocus()`, `tkClose()`, `tkSend()`, `tkShow()`
- `tkProjectMenu()` L534 → `tkSetMode()`, `tkShow()`, `tkRenameProject()`, `tkDeleteProject()`
- `tkBucketMenu()` L544 → `tkRenameBucket()`, `tkFocus()`, `tkSend()`, `tkShow()`
- `tkAsk()` L555 → `tkFocus()`
- `tkNewProject()` L561 → `tkAsk()`, `tkSend()`, `tkLoadMeta()`, `tkShow()`
- `tkRenameProject()` L570 → `tkAsk()`, `tkLoadMeta()`, `tkRender()`, `tkSend()`
- `tkDeleteProject()` L575 → `tkFocus()`, `tkSend()`, `tkLoadMeta()`, `tkShow()`
- `tkNewBucket()` L583 → `tkAsk()`, `tkSend()`, `tkShow()`
- `tkRenameBucket()` L588 → `tkAsk()`, `tkSend()`, `tkShow()`
- `tkClose()` L595 → `tkMarkSelected()`, `tkFocus()`
- `tkMarkSelected()` L603
- `tkOpen()` L609 → `tkSend()`, `tkShow()`, `tkToggleDone()`, `tkYmd()`, `tkKeepFocus()`, `tkColor()`, `tkAsk()`, `tkDelete()`, `tkMarkSelected()`
- `tkKeepFocus()` L721
- `tkFocus()` L727
- `tkKeys()` L732 → `tkClose()`, `tkToggleDone()`, `tkOpen()`, `tkDelete()`, `tkSetMode()`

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
- `terminalOpen()` L578
- `openTerminal()` L584 → `mainTerm()`, `showTerminalWindow()`, `terminalReady()`, `startTerminal()`, `newTerminal()`
- `openTerminalAt()` L603 → `newTerminalWindow()`, `terminalReady()`, `mainTerm()`, `showTerminalWindow()`, `sendTerminal()`, `newTerminal()`
- `newTerminalWindow()` L618 → `openTerminal()`, `terminalReady()`, `makeTerm()`, `closeTerminal()`, `hideTerminal()`, `newTerminal()`
- `terminalReady()` L641 → `terminalOffDialog()`
- `terminalOffDialog()` L650
- `newTerminal()` L662 → `showTerminalWindow()`, `measureTerminal()`, `startTerminal()`
- `measureTerminal()` L680
- `showTerminalWindow()` L696
- `startTerminal()` L698 → `showTerminalWindow()`, `measureTerminal()`, `TermScreen`, `sendTerminal()`, `connectTerminal()`
- `connectTerminal()` L715 → `measureTerminal()`, `endTerminal()`, `reconnectTerminal()`
- `reconnectTerminal()` L768 → `endTerminal()`
- `endTerminal()` L782
- `sendTerminal()` L794
- `resizeTerminal()` L800 → `measureTerminal()`
- `closeTerminal()` L812 → `hideTerminal()`
- `hideTerminal()` L831
- `termKeysBar()` L849 → `termModsShow()`, `sendTerminal()`, `termKeyWithMods()`, `termModsUsed()`
- `termModsShow()` L890
- `termKeyWithMods()` L899 → `keySequence()`
- `termModsDown()` L903
- `termModsUsed()` L904 → `termModsShow()`
- `termCell()` L911
- `termMouseReport()` L916
- `termMouse()` L921 → `termCell()`, `sendTerminal()`, `termMouseReport()`
- `wireTerminal()` L943 → `termMouse()`, `termCell()`, `termMouseReport()`, `resizeTerminal()`, `termKeysBar()`, `closeTerminal()`, `termModsDown()`, `keySequence()`, `sendTerminal()`, `termModsUsed()`
- … and 1 less-connected functions

### `app/static/tiling.js`

- `tilingOn()` L27
- `windowLayout()` L30
- `setWindowLayout()` L31 → `windowLayout()`, `winLayout()`
- `tilesReset()` L40
- `wsShown()` L48
- `wsCurrent()` L50 → `wsShown()`
- `wsPrevious()` L51
- `wsOf()` L52 → `wsShown()`
- `wsHere()` L53 → `wsOf()`, `wsShown()`
- `wsClaim()` L56 → `wsShown()`
- `wsFollow()` L62 → `wsShown()`
- `wsRefresh()` L68 → `wsHere()`
- `wsRegroup()` L74
- `wsWindows()` L84 → `wsOf()`
- `switchWorkspace()` L90 → `wsWindows()`, `wsHere()`, `winLayout()`, `wsOsd()`, `wsShown()`
- `moveToWorkspace()` L126 → `wsOf()`, `switchWorkspace()`
- `wsBox()` L139 → `tilingOn()`
- `wsOsd()` L149 → `wsMapAway()`, `wsShown()`, `wsWindows()`, `wsBox()`
- `wsMapAway()` L186
- `tileLeaves()` L194
- `tilePath()` L195
- `tileInsert()` L201 → `tileLeaves()`, `tilePath()`
- `tileRemove()` L216 → `tilePath()`
- `tileArea()` L226
- `tileScreen()` L232
- `tileKey()` L233 → `tileScreen()`, `wsOf()`
- `tileMoveTo()` L235 → `wsShown()`
- `tileLay()` L241
- `tiledHere()` L259 → `tileScreen()`, `tilingOn()`, `wsOf()`, `wsShown()`
- `tileBox()` L266 → `tiledHere()`
- `winLayout()` L270 → `wsShown()`, `tileArea()`, `tiledHere()`, `tileScreen()`, `tileLeaves()`, `tileRemove()`, `tileInsert()`, `tileLay()`
- `tileDrop()` L292 → `tileBox()`, `tileSwap()`, `tileMoveTo()`, `tileScreen()`
- `tileSwap()` L303 → `tilePath()`, `tileKey()`
- `toggleFloating()` L316 → `tilingOn()`, `centerWindow()`, `winLayout()`
- `centerWindow()` L329 → `tileBox()`
- `resizeActive()` L342 → `tileBox()`, `tileKey()`, `tilePath()`, `winLayout()`
- `windowToward()` L371 → `wsHere()`
- `focusToward()` L389 → `windowToward()`, `wsHere()`
- `moveToward()` L400 → `tileBox()`, `windowToward()`, `tileSwap()`, `tileScreen()`, `tileMoveTo()`, `winLayout()`, `wsFollow()`
- `powerMenu()` L434
- `closeActive()` L449
- `openOrNew()` L458

### `app/static/tv.js`

- `tvOn()` L81
- `setTv()` L83 → `tvOn()`, `tvShow()`, `tvControlCenterClose()`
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

### `app/static/welcome.js`

- `welcomeOpen()` L18
- `openWelcome()` L20 → `welcomeLinks()`, `renderWelcome()`
- `closeWelcome()` L38 → `welcomeOpen()`, `spotlight()`
- `goWelcome()` L48 → `renderWelcome()`
- `welcomeTo()` L54 → `closeWelcome()`
- `renderWelcome()` L61 → `spotlight()`
- `spotlight()` L85
- `welcomeText()` L97
- `welcomeKnown()` L144
- `lookForApps()` L153 → `welcomeKnown()`, `goWelcome()`, `welcomeOpen()`
- `welcomeLinks()` L291
- `layeredState()` L302
- `welcomeChip()` L331 → `welcomeLinks()`, `layeredState()`
- `welcomeHow()` L363 → `welcomeMapKey()`
- `welcomeMapKey()` L432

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

- `desktopMode()` L24
- `computerScreen()` L30
- `smallTouch()` L35
- `dockHides()` L40 → `winLoad()`
- `dockAway()` L41 → `desktopMode()`, `dockHides()`, `smallTouch()`
- `setDockHide()` L42 → `winSave()`, `desktopMode()`
- `sidewaysPhone()` L63 → `computerScreen()`, `smallTouch()`, `winLoad()`
- `landPhone()` L68 → `sidewaysPhone()`, `winLoad()`
- `setLandStyle()` L69 → `winSave()`, `landSync()`, `desktopMode()`, `winApply()`
- `landOn()` L77 → `desktopMode()`
- `wantDesktop()` L79 → `computerScreen()`, `sidewaysPhone()`, `winLoad()`
- `landSync()` L81 → `landPhone()`, `desktopMode()`, `switchDesktopMode()`, `wantDesktop()`, `landOn()`
- `winLoad()` L95
- `winSave()` L103
- `openInFor()` L156 → `winLoad()`, `firefoxApp()`
- `setOpenIn()` L182 → `winLoad()`, `winSave()`
- `openInItems()` L188 → `openInFor()`, `setOpenIn()`, `firefoxApp()`
- `setDesktopMode()` L233 → `computerScreen()`, `sidewaysPhone()`, `winSave()`, `desktopMode()`, `landSync()`, `switchDesktopMode()`
- `currentMode()` L252 → `desktopMode()`
- `setMode()` L274 → `modeName()`, `currentMode()`, `setModeNow()`, `modeDip()`
- `modeItems()` L289 → `computerScreen()`, `currentMode()`, `setMode()`
- `registerWindow()` L323 → `winFrame()`, `winZoomApply()`
- `winFrame()` L332 → `minimizeWindow()`, `toggleMaximize()`, `winZoom()`, `winPointerDown()`, `winMenu()`
- `zoomFromIcon()` L410 → `homeIcon()`, `sheetToRect()`
- `zoomToIcon()` L421 → `homeIcon()`, `sheetToRect()`
- `openWindow()` L434 → `desktopMode()`, `zoomFromIcon()`, `winPlace()`, `raiseWindow()`, `winDock()`, `winGenie()`
- `closeWindow()` L470 → `winGenieIcon()`, `desktopMode()`, `zoomToIcon()`, `winOnTop()`, `winGenie()`, `winActivateTop()`, `winFocusNext()`, `winDock()`, `winGenieStop()`
- `toggleWindow()` L506 → `desktopMode()`, `raiseWindow()`, `minimizeWindow()`
- `raiseWindow()` L514 → `desktopMode()`, `winScreenOf()`, `winGenie()`, `winDock()`
- `winActivateTop()` L538 → `winScreenOf()`, `raiseWindow()`
- `minimizeWindow()` L561 → `desktopMode()`, `winOnTop()`, `winGenie()`, `winActivateTop()`, `winFocusNext()`, `winDock()`
- `winGenieIcon()` L584 → `winScreenOf()`, `desktopMode()`
- `winGenie()` L601 → `winGenieStop()`
- `winTop()` L651 → `desktopMode()`, `landOn()`
- `winLeft()` L653 → `landOn()`
- `winArea()` L654 → `landOn()`, `landRight()`, `winLeft()`, `dockAway()`, `winTop()`
- `winScreenOf()` L666 → `winPlaceScreen()`
- `winPlaceScreen()` L673 → `winLeft()`, `winTop()`
- `winModeBox()` L683 → `winArea()`, `winScreenOf()`
- `winOnScreen()` L694 → `winLeft()`, `winTop()`
- `winPlace()` L702 → `winArea()`, `winApply()`
- `winApply()` L718 → `landOn()`, `winArea()`, `winModeBox()`, `winLeft()`, `winTop()`
- `winRemember()` L751 → `winSave()`
- `winSnap()` L757 → `winScreenOf()`, `winOnScreen()`, `winApply()`, `winRemember()`
- `toggleMaximize()` L772 → `desktopMode()`, `landOn()`, `winSnap()`
- `winPointerDown()` L778 → `desktopMode()`, `landOn()`, `winDragStart()`
- `winDragStart()` L783 → `raiseWindow()`, `winTop()`, `winScreenOf()`
- `winPointerMove()` L793 → `winTop()`, `winSnapHint()`, `winApply()`
- `winPointerUp()` L844 → `winSnapHint()`, `winTop()`, `winApply()`, `winRemember()`
- `winSnapHint()` L864 → `winArea()`, `winTop()`
- `winKeys()` L878 → `raiseWindow()`, `winTop()`, `winScreenOf()`
- `winMenu()` L900 → `reloadAppWindow()`, `winZoomable()`, `winZoom()`, `winZoomOf()`, `toggleMaximize()`, `winSnap()`, `winKeys()`, `minimizeWindow()`
- `winZoomable()` L936
- `winZoomOf()` L937 → `winLoad()`, `winZoomKind()`
- `winZoomApply()` L939 → `winZoomable()`, `winZoomOf()`
- `winZoom()` L952 → `winZoomable()`, `winZoomOf()`, `winLoad()`, `winZoomKind()`, `winSave()`, `winZoomApply()`
- `winDock()` L1028 → `desktopMode()`, `winDockItem()`, `dockRunMotion()`
- `winDockItem()` L1100 → `openWindow()`, `toggleWindow()`
- `openAppWindow()` L1127 → `toggleWindow()`, `frameCheck()`, `openInFirefox()`, `raiseWindow()`, `closeWindow()`, `headButton()`, `reloadAppWindow()`, `registerWindow()`, `openWindow()`
- `openInFirefox()` L1183 → `appsInTabs()`, `desktopMode()`
- … and 38 less-connected functions

### `app/web/handler.py`

- `Request` L33
- `.do_GET()` L40 → `.dispatch()`
- `.do_HEAD()` L43 → `.dispatch()`
- `.do_POST()` L46 → `.dispatch()`
- `.do_PUT()` L49 → `.dispatch()`
- `.dispatch()` L52 → `find()`, `.cross_site()`, `.send_json()`, `.logged_in()`, `.send()`, `.read_json()`, `.admin()`, `places_on()`
- `.arg()` L75
- `._from_proxy()` L84
- `.client()` L91 → `._from_proxy()`
- `.https()` L96 → `._from_proxy()`
- `.allowed()` L99 → `.client()`
- `.parse_request()` L110 → `.allowed()`, `.client()`, `._from_proxy()`, `note_refused()`
- `.cross_site()` L122
- `.session_token()` L131
- `.logged_in()` L139 → `session_id()`, `.session_token()`
- `.admin()` L146 → `admin_on()`
- `.cookie_header()` L150 → `.https()`
- `.read_json()` L161
- `.length()` L176
- `.send()` L185
- `.send_json()` L199 → `.send()`
- `.send_gzipped()` L203 → `.send()`
- `.serve_static()` L211 → `.send()`, `.serve_file()`
- `.serve_file()` L219 → `.send()`
- `.pass_on()` L231
- `.send_file_stream()` L254
- `.send_zip()` L295 → `zip_members()`
- `.websocket()` L335 → `.send_json()`, `WebSocket`
- `.log_message()` L357 → `.client()`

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
- `env_get()` L43
- `env_set()` L50
- `ask()` L63 → `env_get()`, `interactive()`, `env_set()`
- `guess_networks()` L73
- `guess_host()` L77
- `guess_roots()` L85
- `guess_root()` L96
- `guess_tz()` L104
- `configure()` L108 → `step()`, `env_set()`, `ask()`, `warn()`, `info()`
- `helper_possible()` L146 → `warn()`, `die()`
- `install_power()` L162 → `die()`
- `install_units()` L182
- `install_agent()` L200 → `step()`, `helper_possible()`, `install_power()`, `install_units()`, `info()`, `install_terminal()`
- `install_terminal()` L211 → `info()`, `install_units()`
- `connect()` L232 → `step()`, `interactive()`, `warn()`
- `discover()` L240 → `step()`, `warn()`
- `start()` L249 → `step()`, `env_get()`, `say()`
- `homelab_get()` L268
- `copy_in_place()` L273
- `use_docker()` L276
- `homelab_configure()` L282 → `step()`, `die()`, `env_set()`, `ask()`, `copy_in_place()`, `env_get()`, `info()`
- `homelab_helper()` L311 → `step()`, `helper_possible()`, `install_power()`, `install_units()`, `info()`, `install_terminal()`
- `homelab_start()` L320 → `step()`, `use_docker()`, `warn()`, `info()`
- `main()` L331 → `die()`, `connect()`, `homelab_configure()`, `homelab_helper()`, `homelab_start()`, `configure()`, `install_agent()`, `discover()`, `start()`
