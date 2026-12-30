#!/bin/sh
# Tries an AppImage as a person would, in a container: no window is opened here. Needs Docker.
#
#     checks/run.sh build/drawblood-VERSION-x86_64.AppImage
#
# checks/sound.py measures the drive, the duck and the swing of build/drawblood:
#
#     uv run --no-project --with numpy checks/sound.py
set -eu
here=$(cd -- "$(dirname -- "$0")" && pwd)
app=$(realpath "$1")
out=$(mktemp -d)
echo "pictures in $out"
docker run --rm -v "$here:/t:ro" -v "$app:/app:ro" -v "$here/../demo/demo.vein:/demo.vein:ro" -v "$out:/out" debian:13 bash /t/inside.sh
