# Tests

```
tests/run.sh
```

It takes less than a minute on a busy Raspberry Pi 4 and needs only Docker. Small containers start side by side, one each for the server, AI, Chats and the page, and are gone afterwards. They have no network, see this folder read-only and keep their data in memory, so nothing of yours is read or changed. It prints each part's results by itself and ends with 1 when something failed. `tests/run.sh server` runs one of them (or `ai`, `chats`, `pages`).

**server/** checks the Python side with its own `unittest`. `world.py` is a made-up life: a few people, their photos, calls, events and trips, and one small server that stands in for Immich, Monica, Mealie, Gitea, qBittorrent, Paperless and Jellyfin. Each test starts with that same life. The requests go through adlerOS's real request handler, logged in, and the AI tools through `/mcp` with a key. Mail is the one app that's replaced inside adlerOS, since it would need a mail server.

**pages/** checks the JavaScript with Node and no packages. `page.mjs` reads `index.html` into a small stand-in for a browser's page and runs every script in its order. It doesn't draw anything, so how things look is still for your own eyes.

To add one, put a `test_something.py` in `server/` or a `something.test.mjs` in `pages/`, and it's found by itself. Use invented names only. When a test fails because the app is wrong, fix the app and leave the test as it is.
