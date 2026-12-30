#!/bin/sh
# Captures a second of a virtual PipeWire source and checks the take through the test suite.
# Needs a running PipeWire and pw-cli; creates and removes a null source of its own.
set -eu
cd "$(dirname "$0")/.."
fifo="${TMPDIR:-/tmp}/drawblood-capture-fifo.$$"
rm -f "$fifo"
mkfifo "$fifo"
pw-cli < "$fifo" >/dev/null 2>&1 &
pid=$!
exec 3>"$fifo"
echo 'create-node adapter { factory.name = support.null-audio-sink node.name = drawblood-test-src node.description = Drawblood test source media.class = Audio/Source/Virtual audio.position = [ FL FR ] monitor.passthrough = true }' >&3
sleep 1
status=0
DRAWBLOOD_TEST_SOURCE=drawblood-test-src blood test src/capture_tests.blood -k "real PipeWire" || status=$?
echo quit >&3
exec 3>&-
sleep 0.2
kill "$pid" 2>/dev/null || true
wait "$pid" 2>/dev/null || true
rm -f "$fifo"
exit "$status"
