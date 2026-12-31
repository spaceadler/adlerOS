"""Writes what Synapse and the bridges need, before they start.

Runs on every `docker compose up` and only fills in what's missing, so your own
changes to synapse/homeserver.yaml and bridges/*/config.yaml stay. The one
thing it does change is Telegram's API keys, whenever they're set in .env.
JSON is valid YAML, which is why the files start out looking like JSON."""
import json
import os
import re
import secrets
from pathlib import Path

import psycopg2
import yaml
from signedjson.key import generate_signing_key, write_signing_keys

SYNAPSE = Path("/work/synapse")
BRIDGES = Path("/work/bridges")
SYNAPSE_UID = 991   # the user the Synapse image runs as
DB_PASSWORD = os.environ["DB_PASSWORD"]
PORTS = {"whatsapp": 29318, "instagram": 29330, "telegram": 29317, "signal": 29328, "discord": 29334}


def write(path, data, uid=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    path.touch(mode=0o600)
    path.write_text(text)
    path.chmod(0o600)
    if uid is not None:
        os.chown(path, uid, uid)


def make_databases():
    db = psycopg2.connect(host="db", user="matrix", password=DB_PASSWORD, dbname="postgres")
    db.autocommit = True
    cur = db.cursor()
    cur.execute("SELECT datname FROM pg_database")
    there = {row[0] for row in cur.fetchall()}
    for name in ("synapse", *PORTS):
        if name not in there:
            # Synapse refuses any collation but C.
            cur.execute(f"CREATE DATABASE {name} ENCODING 'UTF8' LC_COLLATE 'C' LC_CTYPE 'C' TEMPLATE template0")
            print("made the database", name)
    db.close()


def database(name):
    return f"postgres://matrix:{DB_PASSWORD}@db/{name}?sslmode=disable"


def synapse_config(server):
    """The homeserver: yours alone, so no federation and no sign-ups."""
    return {
        "server_name": server,
        "pid_file": "/tmp/homeserver.pid",
        "listeners": [{"port": 8008, "type": "http", "tls": False, "x_forwarded": True, "bind_addresses": ["0.0.0.0"],
                       "resources": [{"names": ["client"], "compress": False}]}],
        "database": {"name": "psycopg2", "args": {"user": "matrix", "password": DB_PASSWORD, "dbname": "synapse",
                                                   "host": "db", "cp_min": 2, "cp_max": 10}},
        "log_config": "/data/log.yaml",
        "media_store_path": "/data/media",
        "signing_key_path": "/data/signing.key",
        "max_upload_size": "200M",
        "enable_registration": False,
        "registration_shared_secret": secrets.token_hex(32),
        "macaroon_secret_key": secrets.token_hex(32),
        "form_secret": secrets.token_hex(32),
        "report_stats": False,
        "federation_domain_whitelist": [],
        "trusted_key_servers": [],
        "allow_public_rooms_over_federation": False,
        "encryption_enabled_by_default_for_room_type": "off",
        "url_preview_enabled": False,
        "presence": {"enabled": False},
        # Phone notifications go through the app maker's servers: send them
        # only that there is something new, never what it says.
        "push": {"include_content": False},
        "caches": {"global_factor": 0.5},
        "app_service_config_files": [],
    }


def registration(name, server, as_token, hs_token):
    host = re.escape(server)
    return {
        "id": name, "url": f"http://{name}:{PORTS[name]}", "as_token": as_token, "hs_token": hs_token,
        "sender_localpart": secrets.token_hex(16), "rate_limited": False,
        "namespaces": {"users": [{"regex": f"^@{name}bot:{host}$", "exclusive": True},
                                 {"regex": f"^@{name}_.*:{host}$", "exclusive": True}]},
        "de.sorunome.msc2409.push_ephemeral": True, "receive_ephemeral": True,
    }


def bridge_config(name, server, owner, as_token, hs_token, puppet):
    """Only what differs from the bridge's own defaults; it adds the rest."""
    home = {"address": "http://synapse:8008", "domain": server}
    service = {"address": f"http://{name}:{PORTS[name]}", "hostname": "0.0.0.0", "port": PORTS[name],
               "id": name, "as_token": as_token, "hs_token": hs_token}
    logs = {"min_level": "info", "writers": [{"type": "stdout", "format": "pretty"}]}
    who = {f"@{owner}:{server}": "admin"}
    if name == "discord":   # still on the older kind of config
        limits = {"dm": 200, "channel": 50, "thread": 50}
        return {
            "homeserver": home,
            "appservice": {**service, "database": {"type": "postgres", "uri": database(name)}},
            "bridge": {"permissions": who, "federate_rooms": False, "login_shared_secret_map": {server: f"as_token:{puppet}"},
                       "backfill": {"forward_limits": {"initial": limits, "missed": limits}}},
            "logging": logs,
        }
    config = {
        "homeserver": home, "appservice": service,
        "database": {"type": "postgres", "uri": database(name)},
        "bridge": {"permissions": who},
        "matrix": {"federate_rooms": False},
        "double_puppet": {"secrets": {server: f"as_token:{puppet}"}},
        "backfill": {"enabled": True, "max_initial_messages": 200, "max_catchup_messages": 500},
        "logging": logs,
    }
    if name == "whatsapp":
        # The phone sends its history once, when it's linked: ask for all of it.
        config["network"] = {"os_name": "Chats", "history_sync": {
            "request_full_sync": True,
            "full_sync_config": {"days_limit": 3650, "size_mb_limit": 10240, "storage_quota_mb": 10240}}}
        config["backfill"]["max_initial_messages"] = 1000
    if name == "signal":
        config["network"] = {"device_name": "Chats"}
    return config


def main():
    make_databases()
    main_file = SYNAPSE / "homeserver.yaml"
    if main_file.exists():
        config = yaml.safe_load(main_file.read_text())
    else:
        config = synapse_config(os.environ["SERVER_NAME"])
    # The server's name is part of every message in it, so it's never changed.
    server = config["server_name"]
    SYNAPSE.mkdir(exist_ok=True)
    os.chown(SYNAPSE, SYNAPSE_UID, SYNAPSE_UID)
    if not (SYNAPSE / "signing.key").exists():
        write(SYNAPSE / "signing.key", "", SYNAPSE_UID)
        with open(SYNAPSE / "signing.key", "w") as f:
            write_signing_keys(f, [generate_signing_key("a_" + secrets.token_hex(2))])
    if not (SYNAPSE / "log.yaml").exists():
        write(SYNAPSE / "log.yaml", {
            "version": 1, "disable_existing_loggers": False,
            "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
            "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
            "root": {"level": "WARNING", "handlers": ["console"]}}, SYNAPSE_UID)

    # One more registration lets the bridges post what you write in WhatsApp
    # and the others as you, instead of as a stand-in ("double puppeting").
    services = SYNAPSE / "bridges"
    services.mkdir(exist_ok=True)
    os.chown(services, SYNAPSE_UID, SYNAPSE_UID)
    puppet_file = services / "doublepuppet.yaml"
    if not puppet_file.exists():
        write(puppet_file, {
            "id": "doublepuppet", "url": None, "as_token": secrets.token_hex(32), "hs_token": secrets.token_hex(32),
            "sender_localpart": secrets.token_hex(16), "rate_limited": False,
            "namespaces": {"users": [{"regex": f"^@.*:{re.escape(server)}$", "exclusive": False}]}}, SYNAPSE_UID)
    puppet = yaml.safe_load(puppet_file.read_text())["as_token"]

    for name in PORTS:
        folder = BRIDGES / name
        if not (folder / "config.yaml").exists():
            as_token, hs_token = secrets.token_hex(32), secrets.token_hex(32)
            entry = registration(name, server, as_token, hs_token)
            write(folder / "registration.yaml", entry)
            write(services / f"{name}.yaml", entry, SYNAPSE_UID)
            write(folder / "config.yaml", bridge_config(name, server, os.environ["MATRIX_USER"], as_token, hs_token, puppet))
            print("set up", name)

    api_id, api_hash = os.environ.get("TELEGRAM_API_ID", "").strip(), os.environ.get("TELEGRAM_API_HASH", "").strip()
    if api_id and api_hash:
        path = BRIDGES / "telegram" / "config.yaml"
        telegram = yaml.safe_load(path.read_text())
        network = telegram.setdefault("network", {})
        if (network.get("api_id"), network.get("api_hash")) != (int(api_id), api_hash):
            network.update(api_id=int(api_id), api_hash=api_hash)
            path.write_text(json.dumps(telegram, indent=2, ensure_ascii=False) + "\n")
            print("put the API keys in Telegram's config")

    files = ["/data/bridges/doublepuppet.yaml", *(f"/data/bridges/{name}.yaml" for name in PORTS)]
    missing = [f for f in files if f not in (config.get("app_service_config_files") or [])]
    if missing or not main_file.exists():
        config["app_service_config_files"] = (config.get("app_service_config_files") or []) + missing
        write(main_file, config, SYNAPSE_UID)
    print("ready:", server)


main()
