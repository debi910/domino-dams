#!/usr/bin/env bash
# Download NHDPlus V2.1 for all 21 lower-48 VPUs (flowlines, attributes, EROM flow) from the EPA public
# S3 bucket (about 3 GB), then extract. File names carry version suffixes, so they come from the bucket listing.
set -euo pipefail
OUT=${1:-raw/nhdall}; mkdir -p "$OUT"; cd "$OUT"
B=https://dmap-data-commons-ow.s3.amazonaws.com
for d in CA CO GB GL MA MS NE PN RG SA SR TX; do
  curl -sSf "$B/?list-type=2&prefix=NHDPlusV21/Data/NHDPlus$d/"
done | grep -oP '(?<=<Key>)[^<]+(?=</Key>)' | grep -E '(NHDSnapshot|NHDPlusAttributes|EROMExtension)_[0-9]+\.7z$' > keys.txt
xargs -P 6 -I{} sh -c 'f=$(basename {}); [ -s "$f" ] || curl -sSf -o "$f" "'"$B"'/{}"' < keys.txt
for f in *.7z; do v=$(echo "$f" | sed -E 's/NHDPlusV21_[A-Z]+_([0-9]+[A-Z]?)_.*/\1/'); mkdir -p "x/$v"
  [ -e "x/$v/.${f}.done" ] || { 7z x -y -o"x/$v" "$f" >/dev/null 2>&1 || python -c "import py7zr,sys;py7zr.SevenZipFile(sys.argv[1]).extractall(sys.argv[2])" "$f" "x/$v"; touch "x/$v/.${f}.done"; }
done
echo done
