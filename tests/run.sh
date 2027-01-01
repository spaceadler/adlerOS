#!/bin/sh
# Runs adlerOS's tests: the server's (Python) and the page's (Node), each in a
# throwaway container with no network, this folder read-only and an empty data
# folder in memory. Nothing of yours is read, asked or changed.
#
#   tests/run.sh            both, at the same time
#   tests/run.sh server     one of them (or: pages)
#
# Ends with 1 when a test failed.
repo=$(cd "$(dirname "$0")/.." && pwd) || exit 1
out=$(mktemp -d) || exit 1
trap 'rm -rf "$out"' EXIT
trap 'docker rm -f "adleros-tests-server-$$" "adleros-tests-pages-$$" >/dev/null 2>&1; exit 130' INT TERM

contained() {  # its name, then what docker run takes
  name=$1; shift
  docker run --rm --name "adleros-tests-$name-$$" --network none --memory 300m --read-only --cap-drop ALL --user "$(id -u):$(id -g)" --tmpfs /tmp -v "$repo:/repo:ro" "$@"
}
server() {
  contained server --tmpfs /data:mode=1777 --tmpfs /storage:mode=1777 -e ADLEROS_TESTS=container -e PYTHONDONTWRITEBYTECODE=1 \
    python:3.13-alpine python -m unittest discover -s /repo/tests/server
}
pages() {
  contained pages -w /repo/tests/pages -e TZ=Europe/Zurich node:22-alpine node --test --test-concurrency=2 --test-reporter=spec
}

case ${1:-both} in
  both) parts="server pages" ;;
  server|pages) parts=$1 ;;
  *) echo "server, pages, or nothing for both" >&2; exit 2 ;;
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
