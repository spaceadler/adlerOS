#!/bin/sh
# Runs adlerOS's tests: the server's (Python) and the page's (Node), each in a
# throwaway container with no network, this folder read-only and an empty data
# folder in memory. Nothing of yours is read, asked or changed.
#
#   tests/run.sh            all of them, at the same time
#   tests/run.sh server     one of them (or: register, ai, chats, suggest, pages)
#
# AI and Chats have a made-up world of their own, so each runs by itself.
#
# Ends with 1 when a test failed.
repo=$(cd "$(dirname "$0")/.." && pwd) || exit 1
out=$(mktemp -d) || exit 1
# One run at a time, and after everything else that wants the processor.
exec 9>"/tmp/adleros-tests-$(id -u).lock" && { command -v flock >/dev/null && flock 9; }
trap 'rm -rf "$out"' EXIT
trap 'for p in server register ai chats suggest pages; do docker rm -f "adleros-tests-$p-$$"; done >/dev/null 2>&1; exit 130' INT TERM

contained() {  # its name, then what docker run takes
  name=$1; shift
  docker run --rm --name "adleros-tests-$name-$$" --network none --memory 300m --cpu-shares 64 --cpus 1 --read-only --cap-drop ALL --user "$(id -u):$(id -g)" --tmpfs /tmp -v "$repo:/repo:ro" "$@"
}
python_tests() {  # its name, then the files
  name=$1; shift
  contained "$name" --tmpfs /data:mode=1777 --tmpfs /storage:mode=1777 -e ADLEROS_TESTS=container -e PYTHONDONTWRITEBYTECODE=1 -w /repo/tests/server \
    python:3.13-alpine python -m unittest "$@"
}
files() { (cd "$repo/tests/server" && ls test_*.py) | grep "$@"; }
server() { python_tests server $(files -vE '^test_(ai|chats|register|suggest)'); }
register() { python_tests register $(files '^test_register'); }
ai() { python_tests ai $(files '^test_ai'); }
suggest() { python_tests suggest $(files '^test_suggest'); }
chats() { python_tests chats $(files '^test_chats'); }
pages() {
  contained pages -w /repo/tests/pages -e TZ=Europe/Zurich node:22-alpine node --test --test-concurrency=2 --test-reporter=spec
}

case ${1:-all} in
  all) parts="server ai pages"; files '^test_register' >/dev/null && parts="$parts register"; files '^test_chats' >/dev/null && parts="$parts chats"; files '^test_suggest' >/dev/null && parts="$parts suggest" ;;
  server|register|ai|chats|suggest|pages) parts=$1 ;;
  *) echo "server, register, ai, chats, suggest, pages, or nothing for all of them" >&2; exit 2 ;;
esac
for part in $parts; do
  { "$part" >"$out/$part" 2>&1; echo $? >"$out/$part.ended"; } &
done
wait
failed=0
for part in $parts; do
  printf '\n======== %s ========\n' "$part"
  cat "$out/$part"
  [ "$(cat "$out/$part.ended")" = 0 ] || { failed=1; wrong="$wrong $part"; }
done
[ $failed = 0 ] && printf '\nAll passed.\n' || printf '\nFailed:%s\n' "$wrong"
exit $failed
