# drawblood

A small native studio for Linux to write music on a piano roll. It is written in
[Blood](https://github.com/anomalyco/blood), draws with the GPU and plays through PipeWire.

![drawblood](docs/drawblood.png)

- Up to 16 tracks, each on a built-in synth, drums, a WAV file or a VST3 instrument.
- A mixer with volume, pan, reverb and delay.
- Songs are `.vein` files: plain text that you can read and compare.
- Export to 24-bit WAV, from the window or the command line.
- A recovery copy every minute, in case something goes wrong.

This is version 0.1.0. It is young: keep copies of what matters to you.

## Install

You need Linux on x86-64, PipeWire, a GPU with Vulkan, and:

- [Blood](https://github.com/anomalyco/blood) 0.0.25 and Clang 16 or later, to build.
- `libpipewire`, `libX11`, `libxcb`, `libxkbcommon`, `wayland`, `harfbuzz`, `fontconfig`, `freetype`
  and [`wgpu-native`](https://github.com/gfx-rs/wgpu-native) 29, with their headers.
- `kdialog` or `zenity`, to choose files.

```sh
blood build -o build/drawblood
packaging/install.sh
```

That installs into `~/.local`. `PREFIX=/usr/local packaging/install.sh` puts it somewhere else, and
`packaging/install.sh --uninstall` takes it away. On Arch, with `wgpu-native` from the AUR,
`cd packaging && makepkg -si` makes a package.

## Use

```sh
drawblood                                  # a new song
drawblood song.vein                        # open a song, or start it
drawblood demo                             # 2,000 notes to play with
drawblood export song.vein out.wav         # without a window; --loop for only the loop
drawblood song.vein --vst Synth.vst3       # put the first track on a plugin
```

VST3 plugins are looked for in `~/.vst3`, `/usr/lib/vst3` and `/usr/local/lib/vst3`.

On the piano roll, click to draw a note, drag it to move it, drag its end to stretch it and right
click to erase it.

| Keys | |
|---|---|
| Space, Home | Play or stop, go to the start |
| Ctrl+drag | Select |
| Ctrl+A, C, X, V | Select all, copy, cut, paste |
| Ctrl+B | Repeat the selection after itself |
| Arrows, Shift+Up or Down | Move the selection, by an octave |
| Alt | Ignore the grid while dragging |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| Ctrl+wheel | Zoom |
| E | The instrument's window or controls |
| Page Up, Page Down | Previous or next track |
| Tab, Ctrl+M | Change view, mixer |
| Ctrl+L | Everything at once, or one part at a time |
| Ctrl+N, O, S, Shift+S | New, open, save, save as |
| Ctrl+R | Export to WAV |
| Ctrl+Q | Quit |

Settings are in `~/.config/drawblood/settings`, one per line. `buffer 128` is how many frames the
sound card asks for at a time, from 64 to 1024: raise it if the sound breaks up.

## Limits

- A plugin runs inside the program: if it crashes, so does drawblood. The recovery copy remains.
- Only VST3 instruments. No effect plugins, no CLAP, no LV2.
- No audio tracks and no automation.
- MIDI import and export are in the menu, but not ready yet.
- A plugin with random parts may not export exactly the same twice.
