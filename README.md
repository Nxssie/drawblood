<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img alt="drawblood" src="docs/logo-light.svg" width="640">
  </picture>
</h1>

A small native studio for Linux: an arrangement with clips, a piano roll and a mixer. It is written in
[Blood](https://github.com/anomalyco/blood), draws with the GPU and plays through PipeWire.

![The arrangement and the piano roll](docs/drawblood.png)

- Up to 16 tracks, each on a built-in synth, drums, a sampler, a VST3 instrument, or an audio track.
- A session view like a clip launcher: launch the arrangement's clips from a grid of scenes and
  tracks, looping live until stopped.
- Audio tracks play a WAV file laid on the timeline as a clip, at its own pitch and length.
- Record a PipeWire input onto an audio track: R makes a new take clip where playback starts.
- Scales: new and moved notes land on the one you choose, and one click can draw a whole chord.
- Swing, and a key that makes notes a little less exact.
- A mixer with volume, pan, reverb, delay, distortion, compression, and tracks that give way to the kick.
- Two VST3 insert effects per track in a chain: pick them in the mixer, bypass each, and open its
  own window. Both are saved in the song with their states, and the latency a plugin reports is
  compensated across tracks and in exports.
- Automation for any knob, of a track, the master, the effects or the instrument.
- Named markers on the ruler, to jump between sections.
- An AI can write in the open song through MCP, if you set it up. Every change can be undone.
- Songs are `.vein` files: plain text that you can read and compare.
- A browser with instruments, presets, plugins and samples to drag onto a track. Click a preset to
  hear it before you keep it.
- MIDI keyboards, or the computer's own, to play and to record. Metronome, a count-in before
  recording and quantise.
- Export to 24-bit WAV, from the window or the command line. Stems: one WAV for each audible track.
  `.mid` files in and out.
- The tracks are played on several cores.
- A recovery copy every minute, in case something goes wrong.

This is version 0.3.2. It is young: it only runs on Linux. Each plugin runs in a helper process, so
a crash no longer takes drawblood down. Keep copies of what matters to you.

![Copying and splitting clips, and the mixer](docs/drawblood.webp)

The song in the pictures is "Olympus", by Nxssie.

## Install

You need Linux on x86-64, PipeWire and a GPU with Vulkan. Download the AppImage from
[Releases](https://github.com/Nxssie/drawblood/releases/latest) and run it:

```sh
chmod +x drawblood-*.AppImage
./drawblood-*.AppImage
```

It runs on systems from the end of 2023 on: Ubuntu 24.04, Debian 13, Fedora 39 or later. Install
`kdialog` or `zenity` too, if neither is there: they are what asks for files.

On Arch, the same program as a package for pacman, until it is in the AUR:

```sh
git clone https://github.com/Nxssie/drawblood.git
cd drawblood/packaging/aur/drawblood-bin
makepkg -si
```

New to it? "Open the demo song", under "File", and F1 for the keys.

### From source

- [Blood](https://github.com/anomalyco/blood) 0.0.26 and Clang 19 or later, to build.
- `libpipewire`, `alsa-lib`, `libX11`, `libxcb`, `libxkbcommon`, `wayland`, `harfbuzz`, `fontconfig`, `freetype`
  and [`wgpu-native`](https://github.com/gfx-rs/wgpu-native) 29, with their headers.

```sh
blood build -o build/drawblood
packaging/install.sh
```

That installs into `~/.local`. `PREFIX=/usr/local packaging/install.sh` puts it somewhere else, and
`packaging/install.sh --uninstall` takes it away. On Arch, with `wgpu-native` from the AUR,
`cd packaging && makepkg -si` makes a package. `packaging/appimage/build.sh` makes the AppImage, with Docker.

## Use

```sh
drawblood                                  # a new song
drawblood song.vein                        # open a song, or start it
drawblood demo/demo.vein                   # a song to look around in
drawblood export song.vein out.wav         # without a window; --loop for only the loop
drawblood stems song.vein out              # one WAV for each audible track: out - Track 1.wav
drawblood song.vein --vst Synth.vst3       # put the first track on a plugin
drawblood audio song.vein loop.wav         # put the first track on a WAV file, as an audio track
drawblood audio loop.wav                   # a new song whose first track plays that WAV file
drawblood song.vein --wav loop.wav         # the same as `audio`, with any song
```

Drop a `.wav` file from the browser, or choose one under "A WAV file...", and the track becomes an
audio track: the file starts as one clip from the start of the song, as long as it lasts at the
current tempo. In the arrangement, click an audio clip to select it, drag it in time (Alt ignores the
grid; it stops at the next clip), drag its edges to trim it (the right edge may not go past the end
of the WAV), Ctrl+drag a copy where there is room, press Ctrl+E to split it, Ctrl+C, Ctrl+X, Ctrl+V
to copy, cut and paste it at the marker on an audio track of the same WAV, Ctrl+B to repeat it,
and right click or Delete to erase it. It plays at its own pitch, with no time-stretching; where no clip is, the
track is silent. Its volume, pan, sends, distortion, compression, duck, mute, solo and export work as any other
track's. Notes cannot be drawn on it, and its instrument is the file: `.vein` files keep its path,
relative to the song's folder when the file is inside it. If the file is missing the song opens with
that track silent and says so.

On an audio track, R records the chosen PipeWire input as a new take. "Audio input...", under File,
lists the capture sources PipeWire offers (the default source first); "Monitor input", also under
File, mixes the input into what plays while a take is armed or recording, and is off by default:
use headphones, or the speakers can feed back into the microphone. From stopped it counts a bar in
first as for notes; R again, Space or Stop finishes the take, and Escape cancels it without making a
clip or an undo step. The WAV is 24-bit stereo 48 kHz, saved next to the song as
`<song> - take N.wav`, or under `~/.local/state/drawblood/takes/take-<time>.wav` if the song has no
name yet, and becomes one clip from where playback started. The take drops the output delay (the
sound card's and the limiter's) so it lines up with the song; latency on the input side is not
measured or compensated. The chosen input and monitoring are remembered in the settings file as
`input NAME` and `monitor on|off`.

VST3 plugins are looked for in `~/.vst3`, `/usr/lib/vst3` and `/usr/local/lib/vst3`.

Windows instruments work through [yabridge](https://github.com/robbert-vdh/yabridge) and Wine: after
`yabridgectl add FOLDER` and `yabridgectl sync` they are in the list with the others. Tried with Dexed,
and only its sound, not its window.

### With an AI

An assistant that speaks MCP can work on the song that is open: look at it, write and erase notes, add
tracks, and change instruments, the mix, the tempo and the scale. For Claude Code:

```sh
claude mcp add drawblood -- /path/to/drawblood mcp
```

For others, the command is `drawblood mcp`. Each change shows at the bottom of the window and is one
Ctrl+Z. It waits while you are dragging or typing. drawblood gives it no way to open, save or read
files, and sends nothing anywhere: what the assistant reads of your song goes where the assistant does.
With several windows open, it works on the last one opened.

### Session view

The Session tab is a grid of clips for launching live. The columns are scenes, numbered 1 upwards,
and there are at least eight; each row is a track, and each cell is one of the clips that track
already has in the arrangement, in order of start. An audio track shows its audio clips, named after
the file, and launches them the same way. The clips are not copied or saved: the song file stays as
it is, and the session view is only what is playing now. An empty cell is just that.

Click a cell to launch that clip: it loops over the arrangement until stopped. Clicking a cell that
is playing or queued stops that track, which goes back to playing its arrangement. While the song
plays, a launch or a stop waits for the next bar (shown with an outline and a small mark while
queued); from stopped, clicking a cell starts the song from bar 1 at once. A track with a session
clip plays only that clip; a track without one keeps playing the arrangement. The track head stops
that track's session clip and focuses the track. Clicking a scene number, or pressing 1 to 8 while
the session is showing, launches every track's clip in that column (a track with no clip there is
stopped on the bar); "Stop all" (or 0, or Shift+Escape) returns every track to the arrangement on
the next bar. The arrows choose a cell and Enter launches it. The wheel scrolls the tracks, and
Shift+wheel (or a sideways wheel) the scenes; the scene numbers and track heads stay fixed, with
thin scroll bars where the grid overflows. Stop or seek ends every session clip too. Tab cycles the
views; Ctrl+Z does not undo session launches, because they change nothing in the song.

On the piano roll, click to draw a note, drag it to move it, drag its end to stretch it and right
click to erase it.

Click a preset in the browser to hear it for a moment on a track that plays that instrument; nothing
in the song changes. Double click to keep it. Z fits the clip of the notes, or the whole song in the
arrangement, in the window. J plays a short pattern on the track that is shown, in the key and scale,
until you press it again or play the song.

R records what you play. From stopped it first plays one bar of clicks, one on each beat, and then
starts the song and records; R, Space or Escape cancel it. With the song playing, R records at once.
"Count-in before recording", under File, turns the bar on or off.

The key, the scale, the chords and the swing are over the piano roll. What is already written never
moves by itself: "Move the notes to it", in the list of scales, does that. Turn up "Duck" in the mixer
and the track gives way each time the kick plays; right click on it to choose another track.
Turn up "Comp" on a track and its peaks come down, up to 8:1, while a loud signal keeps about its
loudness; a quiet one is left alone and at 0 the compressor is bypassed. Under the instrument name
each strip has two FX cells, FX1 and FX2, played in that order: click an empty cell to choose a
VST3 effect (or right click it), click a cell with an effect to open its window, and right click it
to pick another, bypass it or remove it. Their states are saved in the song; if a file is missing
the song opens with that slot empty, warns, and plays with the rest of the chain. Tracks with
effects of different latency are lined up by delaying the faster ones, and the export trims that
delay so the file starts with the song.

For automation, right click a knob in the mixer, or press A: a band appears under the tracks in the
song view. Click in it to add a point, drag a point to move it and right click one to take it away.
Click the name in its head to draw another curve: the controls and compressor of the track being shown,
the master and the effects. Before the first point a knob stays where you left it; after the last it keeps the
last one. It is saved in the `.vein` file and an AI can draw it with MCP. With the band showing its
REC on and the song playing, turning that knob writes the curve at the playhead.

L loops the clip that is shown, from its start: handy to hear one clip while you shape it.

M puts a marker on the ruler at the playhead and starts typing its name. Click a marker to go to
it, double click to name it, drag it to move it along the song grid (Alt ignores the grid) and
right click to delete it. A marker dragged onto another takes its place.

G joins each selected note to the next one of its pitch (legato), U strums chords from low to high and I turns each chord into an arpeggio. With nothing selected they act on the whole track, and each is one undo step.

| Keys | |
|---|---|
| Space, Home | Play or stop, go to the start |
| Shift+Space | Play only the track that is shown |
| Ctrl+drag | Select |
| Ctrl+A, C, X, V | Select all, copy, cut, paste |
| Ctrl+B | Repeat the selection after itself |
| Arrows, Shift+Up or Down | Move the selection, by an octave |
| Ctrl+E, F2 | Split a clip, name it or its track |
| R | Record, after a bar of clicks when stopped |
| Escape | Cancel a count-in or an audio take |
| J | Jam on this track |
| Q, H | Move to the grid, make it less exact |
| G, U, I | Legato, strum a chord, arpeggio a chord |
| A, L | Show or hide the automation band, loop the clip shown |
| M | Marker at the playhead |
| Ctrl+K | Play with the letters: A to P are notes, Z and X change the octave, C and V how hard |
| Ctrl+Alt+B, Ctrl+F | Show the browser, search in it |
| Alt | Ignore the grid and the scale |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| Ctrl+wheel | Zoom |
| Z | Fit what is shown |
| E | The instrument's window or controls |
| Page Up, Page Down | Previous or next track |
| Tab, Ctrl+M | Change view, mixer |
| Ctrl+L | Everything at once, or one part at a time |
| Ctrl+N, O, S, Shift+S | New, open, save, save as |
| Ctrl+R | Export to WAV |
| File > Export stems... | One WAV for each track you hear |
| File > Count-in before recording | A bar of clicks before R records from stopped |
| File > Audio input..., Monitor input | Choose the input source, hear it while armed (use headphones) |
| F1 | Show the keys inside the program |
| Ctrl+Q | Quit |

If the sound breaks up, choose a larger audio buffer under "File". It changes while it plays.
Settings are kept in `~/.config/drawblood/settings`, one per line.

## Limits

- Every VST3 plugin, instrument or effect, runs in a helper process of its own: a crash or a hang
  leaves drawblood up. A crashed instrument falls back to our synth and a crashed effect is
  bypassed, with a notice in the bar; the plugin's path and last state stay in the song, so picking
  it again reloads it. A hung helper is killed when its plugin is unloaded. The helper adds 128
  frames (2 blocks of 64, 2.7 ms at 48 kHz) to the plugin's reported latency, compensated between
  tracks and trimmed in exports like any other plugin latency. It works with every audio buffer
  size from 64 to 1024 samples.
- VST3 instruments, and up to two VST3 insert effects per track in a chain. No CLAP, no LV2.
  Plugin latency (the plugin's own plus the helper's) is compensated between tracks, clamped at
  65536 frames, and only when the plugin reports it through VST3; a change of latency takes effect
  on the next cycle.
- Audio tracks play one WAV file per track, without time-stretching: changing the tempo moves where
  its clips start and end in time, it does not stretch the sound. Audio clips are moved, trimmed
  (to the end of the file), split, erased, copied, cut, pasted, repeated and duplicated with
  Ctrl+drag in the arrangement; a paste or copy only lands where it covers nothing.
- Recording audio compensates the output delay (sound card and limiter), not the input side;
  monitoring is off by default and only while a take is armed or recording. It captures the chosen
  PipeWire source, or the default one.
- A plugin with random parts may not export exactly the same twice.

## Contributing

Reports of what breaks are welcome, with the song if it can be shared. Code from others is not being
taken yet: how contributions will be licensed has to be settled first.

## Licence

Copyright (C) 2026 Carlos Sánchez (Nxssie)

drawblood is free software: you can redistribute it and/or modify it under the terms of the GNU
General Public License as published by the Free Software Foundation, either version 3 of the License,
or (at your option) any later version. It comes without any warranty. See [LICENSE](LICENSE).

What you make with it is yours: the licence does not reach your songs or the audio you export.

Blood and its packages, which end up inside the program, are under the MIT licence.
