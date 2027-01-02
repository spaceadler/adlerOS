#!/bin/sh
# Gets the map for Places and Car mode: a part of OpenStreetMap, cut out of
# Protomaps' daily file of the whole world. Run it on this machine, as yourself:
#
#   agent/get-map.sh switzerland            one of the regions below
#   agent/get-map.sh europe 12              less detail: up to zoom 12 (15 is all of it)
#   agent/get-map.sh alps 5.5,43.5,16.5,48.5     any box: west,south,east,north
#
# It says how big the result will be and asks before it downloads. Nothing of
# yours is sent: the site sees this machine's internet address and the region.
# The newest file in data/maps is the one adlerOS draws. Run it again in a
# year or so for newer streets. ADLEROS_DATA names another data folder.
set -eu

VERSION=1.31.2   # go-pmtiles, which cuts the piece out (BSD 3-clause)
ARM=f8bd47e7ea866863489cad588fbaf2f31f42e5821f7a03f009b3769f05801cb1
INTEL=3ed7dbf4ec2e6dfe5e25b6f70d1ffc932729f93c86db353bf514dd71010a312f

region() {
  case $1 in
    austria) echo 9.4,46.3,17.2,49.1 ;;
    benelux) echo 2.5,49.4,7.3,53.7 ;;
    britain) echo -8.7,49.8,1.9,60.9 ;;
    europe) echo -25,34,45,72 ;;
    france) echo -5.3,41.3,9.7,51.2 ;;
    germany) echo 5.8,47.2,15.1,55.1 ;;
    iberia) echo -9.6,35.9,4.4,43.9 ;;
    italy) echo 6.6,35.4,18.6,47.1 ;;
    switzerland) echo 5.9,45.8,10.5,47.9 ;;
    *) return 1 ;;
  esac
}
stop() { echo "$*" >&2; exit 1; }
usage() { sed -n '2,13s/^# \{0,1\}//p' "$0"; echo; echo "Regions: austria benelux britain europe france germany iberia italy switzerland"; exit "$1"; }

yes=
[ "${1:-}" = --yes ] && { yes=1; shift; }
case ${1:-} in ''|-h|--help) usage 0 ;; esac
name=$1; shift
echo "$name" | grep -Eqx '[A-Za-z0-9][A-Za-z0-9_-]{0,60}' || stop "A name has letters, numbers, - and _ only."
number='-?[0-9]{1,3}(\.[0-9]+)?'
if echo "${1:-}" | grep -Eqxe "$number,$number,$number,$number"; then box=$1; shift; else box=$(region "$name") || stop "There's no region called $name here. Give its box too: west,south,east,north."; fi
zoom=${1:-15}
echo "$zoom" | grep -Eqx '[1-9]|1[0-5]' || stop "The detail goes from 1 to 15."

here=$(cd "$(dirname "$0")/.." && pwd)
data=${ADLEROS_DATA:-$here/data}
[ -d "$data" ] || stop "There's no $data. Name adlerOS's data folder in ADLEROS_DATA."
maps=$data/maps
mkdir -p "$maps"
temp=$(mktemp -d)
part=$maps/.$name.part
trap 'rm -rf "$temp" "$part"' EXIT
trap 'exit 130' INT TERM

case $(uname -m) in
  aarch64|arm64) kind=arm64 sum=$ARM ;;
  x86_64|amd64) kind=x86_64 sum=$INTEL ;;
  *) stop "There's no pmtiles for this kind of machine ($(uname -m))." ;;
esac
echo "Getting the tool that cuts the map (pmtiles $VERSION, 16 MB)."
curl -fsSL -o "$temp/tool.tar.gz" "https://github.com/protomaps/go-pmtiles/releases/download/v$VERSION/go-pmtiles_${VERSION}_Linux_$kind.tar.gz" || stop "Couldn't get it."
echo "$sum  $temp/tool.tar.gz" | sha256sum -c - >/dev/null 2>&1 || stop "What came isn't the pmtiles this script knows, so it isn't run."
mkdir "$temp/tool"
tar -xzf "$temp/tool.tar.gz" -C "$temp/tool" pmtiles

# The newest day there is. A build is done some hours into the day.
world=
for back in 0 1 2 3 4 5; do
  day=$(date -u -d "$back days ago" +%Y%m%d 2>/dev/null || date -u -D %s -d $(($(date +%s) - back * 86400)) +%Y%m%d)
  if curl -fsSI "https://build.protomaps.com/$day.pmtiles" >/dev/null 2>&1; then world=https://build.protomaps.com/$day.pmtiles; break; fi
done
[ -n "$world" ] || stop "Protomaps has no map of the last days, or can't be reached."

echo "Looking how big $name is ($box, up to zoom $zoom, the world of $day)."
"$temp/tool/pmtiles" extract "$world" "$part" --bbox="$box" --maxzoom="$zoom" --dry-run >"$temp/said" 2>&1 || { tail -n 3 "$temp/said" >&2; stop "That didn't work. A whole continent in full detail needs several GB of memory; try a lower detail, 12 for example."; }
size=$(sed -n 's/.* for an archive size of \(.*\)$/\1/p' "$temp/said")
[ -n "$size" ] || stop "The tool didn't say how big it is."
echo
echo "  The map of $name: $size"
echo "  Free there now:   $(df -h "$maps" | awk 'NR == 2 {print $4}')B"
echo
if [ -z "$yes" ]; then
  printf 'Download it? [y/N] '
  read -r answer || answer=
  case $answer in y|Y|yes) ;; *) echo "Nothing was downloaded."; exit 0 ;; esac
fi
need=$(echo "$size" | awk '{u = $2 == "GB" ? 1e6 : $2 == "MB" ? 1e3 : $2 == "TB" ? 1e9 : 1; printf "%d", $1 * u * 1.05}')
[ "$(df -Pk "$maps" | awk 'NR == 2 {print $4}')" -gt "$need" ] || stop "It doesn't fit."

"$temp/tool/pmtiles" extract "$world" "$part" --bbox="$box" --maxzoom="$zoom"
chmod 644 "$part"
mv "$part" "$maps/$name.pmtiles"
echo "Done: $maps/$name.pmtiles. Open Places again and it's there."
for other in "$maps"/*.pmtiles; do
  [ "$other" = "$maps/$name.pmtiles" ] || echo "An older map is still there too, and isn't used any more: $other"
done
