#!/bin/bash
# In the container of run.sh.
export DEBIAN_FRONTEND=noninteractive; apt-get update -qq >/dev/null; apt-get install -y -qq --no-install-recommends xvfb pipewire pipewire-bin wireplumber libspa-0.2-modules libpipewire-0.3-0 libasound2t64 libx11-6 libx11-xcb1 libxcb1 libxcb-xkb1 libxcb-randr0 libxcb-cursor0 libxkbcommon0 libxkbcommon-x11-0 libwayland-client0 libwayland-cursor0 libwayland-egl1 libharfbuzz0b libfontconfig1 libfreetype6 fonts-noto-core mesa-vulkan-drivers libvulkan1 dbus-x11 python3 xdotool zenity imagemagick x11-utils >/dev/null 2>&1
export XDG_RUNTIME_DIR=/tmp/run HOME=/tmp/h DISPLAY=:9; mkdir -p -m 700 $XDG_RUNTIME_DIR $HOME
mkdir -p /tmp/h/.config/pipewire/pipewire.conf.d; cat > /tmp/h/.config/pipewire/pipewire.conf.d/s.conf <<'X'
context.objects = [ { factory = adapter args = { factory.name = support.null-audio-sink node.name = test-sink media.class = Audio/Sink audio.position = [ FL FR ] priority.session = 1000 priority.driver = 1000 } } ]
X
Xvfb :9 -screen 0 1280x800x24 >/dev/null 2>&1 &
eval "$(dbus-launch --sh-syntax)"; pipewire >/dev/null 2>&1 & sleep 1; wireplumber >/dev/null 2>&1 & sleep 2
cp /app /tmp/d; cd /tmp; ./d --appimage-extract >/dev/null; D=/tmp/squashfs-root/AppRun
cp /demo.vein /tmp/ai.vein; { printf "vein 3\nbpm 100\nloop 7680\nmaster 700\ntrack Other\nlevel 800\n"; for i in $(seq 0 15); do echo "note $((i*480)) 400 $((57+i%5)) 100"; done; } > /tmp/other.vein
$D /tmp/ai.vein >/tmp/w.log 2>&1 & W=$!; sleep 6
python3 /t/window.py $D; bad=$?; kill -0 $W && echo "PASS still open" || bad=1; grep -v 'ALSA\|WARN' /tmp/w.log | tail -5
exit $bad
