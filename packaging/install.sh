#!/bin/sh
# Installs drawblood for this user, or takes it away again:
#
#     packaging/install.sh                       into ~/.local
#     PREFIX=/usr/local packaging/install.sh     somewhere else
#     packaging/install.sh --uninstall           with the same PREFIX
#
# DESTDIR goes before every path, for those who make packages. Songs and settings are never touched.
set -eu

here=$(cd -- "$(dirname -- "$0")" && pwd)
prefix=${PREFIX:-${HOME:?}/.local}
root=${DESTDIR:-}$prefix
program=$here/../build/drawblood

case $prefix in
    /*) ;;
    *) echo "PREFIX has to be a whole path, from /" >&2; exit 2 ;;
esac

# Tells the desktop. A package's own hooks do it when there is a DESTDIR.
refresh() {
    [ -z "${DESTDIR:-}" ] || return 0
    for pair in "update-mime-database mime" "update-desktop-database applications"; do
        dir=$root/share/${pair#* }
        if command -v "${pair% *}" >/dev/null && [ -d "$dir" ]; then "${pair% *}" "$dir" || :; fi
    done
}

case ${1:-} in
    --uninstall)
        rm -f "$root/bin/drawblood" "$root/share/applications/drawblood.desktop" \
            "$root/share/mime/packages/drawblood.xml" "$root/share/icons/hicolor/scalable/apps/drawblood.svg" \
            "$root/share/drawblood/demo.vein"
        rmdir "$root/share/drawblood" 2>/dev/null || :
        refresh
        echo "drawblood is gone from $root"
        exit ;;
    '') ;;
    *) echo "usage: packaging/install.sh [--uninstall]" >&2; exit 2 ;;
esac

if [ ! -x "$program" ]; then
    command -v blood >/dev/null || { echo "build/drawblood is not there, and building it needs Blood: see README.md" >&2; exit 1; }
    (cd -- "$here/.." && blood build -o build/drawblood)
fi

install -Dm755 "$program" "$root/bin/drawblood"
install -Dm644 "$here/drawblood.desktop" "$root/share/applications/drawblood.desktop"
install -Dm644 "$here/drawblood.xml" "$root/share/mime/packages/drawblood.xml"
install -Dm644 "$here/drawblood.svg" "$root/share/icons/hicolor/scalable/apps/drawblood.svg"
install -Dm644 "$here/../demo/demo.vein" "$root/share/drawblood/demo.vein"
refresh

echo "drawblood is in $root/bin"
case :$PATH: in
    *:"$prefix/bin":*) ;;
    *) [ -n "${DESTDIR:-}" ] || echo "that folder is not in your PATH: add it, or the desktop will not find it" ;;
esac
