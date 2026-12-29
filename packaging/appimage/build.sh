#!/bin/sh
# Makes build/drawblood-VERSION-x86_64.AppImage out of the last commit, in a container. Needs Docker.
#
# wgpu-native goes inside the program. PipeWire, ALSA, X11, Wayland and the fonts are the system's:
# they have to match what is running there.
set -eu

here=$(cd -- "$(dirname -- "$0")" && pwd)
root=$here/../..

if [ "${1:-}" != --inside ]; then
    docker build -t drawblood-appimage "$here"
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    git -C "$root" archive --prefix=src/ HEAD | tar x -C "$work"
    docker run --rm -u "$(id -u):$(id -g)" -e HOME=/work/home -v "$work:/work" drawblood-appimage \
        /work/src/packaging/appimage/build.sh --inside
    mkdir -p "$root/build"
    cp "$work"/out/*.AppImage "$root/build/"
    ls -l "$root"/build/*.AppImage
    exit
fi

export PATH="/opt/blood:$PATH" XDG_CACHE_HOME=/work/cache
cd "$root"
mkdir -p "$HOME" /work/out
blood build -o build/drawblood
patchelf --remove-rpath build/drawblood
# Without wgpu-native it still builds, but has no window.
if grep -q "built without the wgpu-native" build/drawblood; then echo "wgpu-native was not found" >&2; exit 1; fi
version=$(build/drawblood --version)
version=${version##* }

app=/work/drawblood.AppDir
DESTDIR=$app PREFIX=/usr packaging/install.sh
ln -s usr/bin/drawblood "$app/AppRun"
ln -s usr/share/applications/drawblood.desktop "$app/drawblood.desktop"
cp packaging/drawblood.svg "$app/"
doc=$app/usr/share/doc/drawblood
mkdir -p "$doc/blood" "$doc/wgpu-native"
cp LICENSE "$doc/"
cp /opt/blood/LICENSE /opt/blood/THIRD-PARTY-NOTICES.md /opt/blood/UNICODE-LICENSE.txt "$doc/blood/"
cp /opt/wgpu/LICENSE.* "$doc/wgpu-native/"

ARCH=x86_64 /opt/appimagetool --appimage-extract-and-run --no-appstream --runtime-file /opt/runtime \
    "$app" "/work/out/drawblood-$version-x86_64.AppImage"
