#!/usr/bin/env python3
"""Writes demo/demo.vein: an original 48-bar melodic house song in A minor.

Run from anywhere: python3 demo/make.py
Standard library only. Fixed seed, so the output is always the same.
"""
import random
from pathlib import Path

PPQ = 960
BAR = 4 * PPQ
BARS = 48
TOTAL = BARS * BAR
BPM = 122
SEED = 122
MASTER = 700
MAX_NOTES = 16384
MAX_AT_ONCE = 8

# A natural minor.
SCALE = {0, 2, 4, 5, 7, 9, 11}
# General MIDI drum pitches the drums track may use.
DRUMS = {36, 38, 39, 42, 46, 49, 51}  # kick, snare, clap, closed hat, open hat, crash, ride

# Copied exactly from presets() in src/synth.blood.
PRESETS = {
    "Warm Keys": [500, 250, 320, 750, 150, 120, 100, 0, 620, 180, 780, 500, 0, 550, 300, 140, 720, 400, 600, 600, 500, 0, 720, 1000],
    "Round Bass": [500, 0, 420, 500, 80, 0, 520, 0, 440, 320, 720, 250, 0, 480, 180, 40, 620, 550, 420, 600, 500, 0, 450, 835],
    "Saw Lead": [500, 620, 350, 750, 420, 250, 0, 0, 780, 240, 660, 450, 0, 560, 600, 140, 600, 800, 540, 680, 430, 250, 520, 930],
    "Pluck": [500, 750, 420, 500, 300, 250, 0, 0, 680, 200, 900, 600, 0, 540, 0, 0, 720, 0, 520, 600, 500, 0, 450, 1000],
    "Muted Pluck": [750, 250, 380, 750, 180, 0, 80, 90, 520, 160, 850, 700, 0, 500, 0, 0, 680, 0, 500, 600, 500, 0, 500, 1000],
    "Bell": [0, 0, 420, 958, 320, 0, 0, 0, 600, 100, 800, 700, 0, 480, 0, 0, 800, 0, 800, 650, 500, 0, 720, 990],
    "Air Pad": [720, 500, 500, 750, 440, 850, 0, 320, 640, 220, 600, 500, 780, 720, 550, 760, 720, 820, 780, 220, 630, 0, 260, 782],
}

# An 8-bar progression in A minor: Am7 - Fmaj7 - C - G - Am7 - Fmaj7 - Dm7 - Em7.
# Each voicing moves at most a few semitones from the one before it.
CHORDS = [
    ("Am7", [57, 60, 64, 67]),
    ("Fmaj7", [57, 60, 65, 69]),
    ("C", [55, 60, 64, 67]),
    ("G", [55, 59, 62, 67]),
    ("Am7", [57, 60, 64, 67]),
    ("Fmaj7", [57, 60, 65, 69]),
    ("Dm7", [57, 60, 62, 65]),
    ("Em7", [55, 59, 62, 64]),
]
ROOTS = [33, 29, 36, 31, 33, 29, 38, 28]

# Automation curves, in the numbering of src/curve.blood: six controls for each track in order
# Level, Pan, Rev, Dly, Drive, Duck. Values from 0 to 1000. A level curve is the gain itself: 470 is
# the Pad's fader, 820 the Drums'.
# Pad (track 3, base 18) rises out of the intro; its echo opens in the break; the Drums (base 0)
# make room in the break and come back with the final.
AUTOMATION = [
    (18, [(0, 140), (8 * BAR, 470)]),
    (21, [(32 * BAR, 180), (34 * BAR, 820), (40 * BAR, 180)]),
    (0, [(32 * BAR, 820), (34 * BAR, 560), (39 * BAR, 560), (40 * BAR, 820)]),
]

SECTIONS = [
    ("intro", 0, 8),
    ("build", 8, 16),
    ("main", 16, 32),
    ("break", 32, 40),
    ("final", 40, 48),
]

# (tick in bar, length, pitch)
MOTIF_A = [
    [(0, 720, 76), (720, 240, 74), (960, 480, 72), (1440, 480, 74),
     (1920, 720, 76), (2640, 240, 74), (2880, 480, 72), (3360, 480, 69)],
    [(0, 960, 69), (960, 480, 72), (1440, 480, 76), (1920, 720, 74),
     (2640, 240, 72), (2880, 960, 69)],
    [(0, 480, 67), (480, 480, 72), (960, 720, 76), (1680, 240, 74),
     (1920, 480, 72), (2400, 480, 74), (2880, 720, 76), (3600, 240, 79)],
    [(0, 1440, 74), (1440, 480, 71), (1920, 720, 74), (2640, 480, 76), (3120, 720, 74)],
    [(0, 720, 76), (720, 240, 74), (960, 480, 72), (1440, 480, 74),
     (1920, 720, 76), (2640, 240, 79), (2880, 480, 76), (3360, 480, 72)],
    [(0, 960, 69), (960, 480, 72), (1440, 480, 76), (1920, 960, 77),
     (2880, 480, 76), (3360, 480, 74)],
    [(0, 720, 74), (720, 240, 72), (960, 960, 69), (1920, 720, 74),
     (2640, 240, 76), (2880, 480, 77), (3360, 480, 74)],
    [(0, 1440, 76), (1440, 480, 74), (1920, 720, 71), (2640, 480, 71), (3120, 600, 76)],
]

MOTIF_B = MOTIF_A[:4] + [
    [(0, 480, 76), (480, 240, 74), (720, 240, 72), (960, 720, 76), (1680, 240, 74),
     (1920, 480, 79), (2400, 480, 76), (2880, 720, 72), (3600, 240, 74)],
    [(0, 720, 72), (720, 240, 74), (960, 480, 76), (1440, 480, 72),
     (1920, 720, 77), (2640, 240, 76), (2880, 480, 74), (3360, 480, 72)],
    [(0, 480, 74), (480, 480, 77), (960, 720, 74), (1680, 240, 72),
     (1920, 960, 69), (2880, 480, 74), (3360, 480, 76)],
    [(0, 1440, 79), (1440, 480, 76), (1920, 720, 74), (2640, 480, 71), (3120, 600, 76)],
]

MOTIF_C = MOTIF_A[:6] + [
    [(0, 720, 74), (720, 240, 72), (960, 960, 69), (1920, 720, 74),
     (2640, 240, 76), (2880, 480, 77), (3360, 480, 79)],
    [(0, 1440, 81), (1440, 480, 79), (1920, 720, 76), (2640, 480, 74), (3120, 660, 69)],
]

ARP_ORDER = [0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1, 0, 1]

rng = random.Random(SEED)


def section(bar):
    for name, lo, hi in SECTIONS:
        if lo <= bar < hi:
            return name
    raise AssertionError(bar)


class Track:
    def __init__(self, name, level, pan=1000, reverb=0, delay=0, plugin=None, preset=None, drive=0, duck=0):
        self.name = name
        self.level = level
        self.pan = pan
        self.reverb = reverb
        self.delay = delay
        self.plugin = plugin
        self.preset = preset
        self.drive = drive
        self.duck = duck
        self.notes = []


def put(track, start, length, pitch, vel):
    """Adds a note, with its velocity humanised but its timing exact."""
    assert 0 <= start and length >= 1 and start + length <= TOTAL, (track.name, start, length)
    assert 1 <= vel <= 127, vel
    v = max(1, min(127, vel + rng.randint(-5, 5)))
    track.notes.append((start, length, pitch, v))


def make_drums(tr):
    for b in range(BARS):
        t = b * BAR
        sec = section(b)
        if sec == "intro":
            if b == 0:
                put(tr, t, 1440, 49, 102)
            put(tr, t, 360, 36, 108)
            put(tr, t + 1920, 360, 36, 92)
            for i in range(8):
                put(tr, t + i * 480, 180, 42, 82 if i % 2 == 0 else 68)
            if b >= 4:
                put(tr, t + 480, 180, 46, 74)
                put(tr, t + 2400, 180, 46, 74)
                put(tr, t + 960, 240, 39, 84)
                put(tr, t + 2880, 240, 39, 88)
            if b == 7:
                for i in range(4):
                    put(tr, t + 2880 + i * 240, 160, 38, 72 + i * 10)
        elif sec == "build":
            if b == 8:
                put(tr, t, 1440, 49, 104)
            for beat in range(4):
                put(tr, t + beat * 960, 360, 36, 108 if beat % 2 == 0 else 100)
            if b >= 12:
                put(tr, t + 960, 240, 39, 96)
                put(tr, t + 2880, 240, 39, 100)
                for i in range(16):
                    if i in (2, 6, 10, 14):
                        put(tr, t + i * 240, 180, 46, 72)
                    else:
                        v = 86 if i % 4 == 0 else (68 if i % 2 == 0 else 54)
                        put(tr, t + i * 240, 180, 42, v)
            else:
                for i in range(8):
                    put(tr, t + i * 480, 180, 42, 80 if i % 2 == 0 else 66)
            if b == 15:
                for i in range(8):
                    put(tr, t + 1920 + i * 240, 160, 38, 60 + i * 8)
        elif sec in ("main", "final"):
            if b in (16, 24, 40):
                put(tr, t, 1440, 49, 110 if b == 40 else 106)
            for beat in range(4):
                put(tr, t + beat * 960, 360, 36, 110 if beat % 2 == 0 else 102)
            put(tr, t + 960, 240, 39, 98)
            put(tr, t + 2880, 240, 39, 104)
            for i in range(16):
                if i in (6, 14):
                    put(tr, t + i * 240, 180, 46, 76)
                else:
                    v = 88 if i % 4 == 0 else (70 if i % 2 == 0 else 56)
                    put(tr, t + i * 240, 180, 42, v)
            if (24 <= b < 32) or b >= 44:
                for beat in range(4):
                    put(tr, t + beat * 960, 180, 51, 66)
            if b in (23, 31, 47):
                for i in range(4):
                    put(tr, t + 2880 + i * 240, 120, 38, 74 + i * 10)
                if b == 47:
                    put(tr, t + 3720, 120, 38, 118)
        elif sec == "break":
            if b < 36:
                for i in range(8):
                    put(tr, t + i * 480, 180, 42, 62 if i % 2 == 0 else 52)
            elif b < 38:
                put(tr, t, 360, 36, 104)
                put(tr, t + 1920, 360, 36, 94)
                for i in range(8):
                    put(tr, t + i * 480, 180, 42, 76 if i % 2 == 0 else 62)
            else:
                for beat in range(4):
                    put(tr, t + beat * 960, 360, 36, 104 if beat % 2 == 0 else 96)
                for i in range(8):
                    put(tr, t + i * 480, 180, 42, 76 if i % 2 == 0 else 62)
            if b == 39:
                for i in range(4):
                    put(tr, t + 2880 + i * 240, 120, 38, 84 + i * 10)


def make_bass(tr):
    for b in range(BARS):
        t = b * BAR
        r = ROOTS[b % 8]
        sec = section(b)
        if sec == "intro":
            if b < 2:
                continue
            if b < 4:
                put(tr, t, 3300, r, 90)
            else:
                put(tr, t, 840, r, 96)
                put(tr, t + 1920, 840, r, 86)
        elif sec == "build":
            pat = [(0, 420, 0, 98), (480, 200, 0, 72), (960, 420, 0, 94), (1440, 200, 0, 72),
                   (1920, 420, 0, 98), (2400, 200, 0, 72), (2880, 420, 0, 94), (3360, 380, 7, 78)]
            for off, ln, iv, v in pat:
                put(tr, t + off, ln, r + iv, v)
        elif sec == "main":
            pat = [(0, 420, 0, 104), (480, 200, 0, 72), (960, 420, 0, 98), (1440, 200, 0, 72),
                   (1920, 420, 0, 102), (2400, 200, 0, 72), (2880, 420, 0, 96), (3360, 420, 12, 84)]
            for off, ln, iv, v in pat:
                put(tr, t + off, ln, r + iv, v)
        elif sec == "break":
            put(tr, t, 1800, r, 90)
            put(tr, t + 1920, 1800, r, 82)
        elif sec == "final":
            pat = [(0, 420, 0, 108), (480, 200, 0, 74), (960, 420, 0, 100), (1440, 200, 0, 74),
                   (1920, 420, 0, 106), (2400, 200, 0, 74), (2880, 420, 0, 98),
                   (3360, 200, 12, 86), (3600, 180, 7, 80)]
            for off, ln, iv, v in pat:
                put(tr, t + off, ln, r + iv, v)


def make_chords(tr):
    for b in range(BARS):
        t = b * BAR
        chord = CHORDS[b % 8][1]
        sec = section(b)
        if sec == "intro":
            if b < 4:
                continue
            hits = [(0, 1680, 76), (1920, 1680, 72)]
        elif sec == "build":
            hits = [(0, 360, 80), (960, 360, 74), (1920, 360, 84), (2880, 540, 80)]
        elif sec == "main":
            hits = [(0, 360, 86), (720, 240, 70), (1440, 300, 80), (2400, 240, 70), (2880, 420, 84)]
        elif sec == "break":
            hits = [(0, 1680, 74), (1920, 1680, 70)]
        else:
            hits = [(0, 360, 90), (720, 240, 74), (1440, 300, 84), (2400, 240, 74), (2880, 420, 88)]
        for off, ln, v in hits:
            for p in chord:
                put(tr, t + off, ln, p, v)


def make_pad(tr):
    vels = {"intro": 70, "build": 74, "main": 78, "break": 74, "final": 82}
    for b in range(BARS):
        t = b * BAR
        for p in CHORDS[b % 8][1]:
            put(tr, t, BAR - 60, p, vels[section(b)])


def make_pluck(tr):
    for b in range(BARS):
        t = b * BAR
        chord = CHORDS[b % 8][1]
        sec = section(b)
        notes = [chord[2] + 12, chord[3] + 12]
        if sec == "intro":
            if b < 4:
                continue
            hits = [(480, 240, 74)]
        elif sec == "build":
            hits = [(480, 240, 78), (1440, 240, 74), (2400, 240, 82), (3360, 240, 70)]
        elif sec == "main":
            hits = [(480, 220, 80), (720, 180, 68), (1440, 220, 78), (2160, 180, 68),
                    (2400, 220, 80), (3360, 220, 76)]
        elif sec == "break":
            hits = [(960, 480, 64), (2880, 480, 60)]
        else:
            hits = [(480, 220, 84), (720, 180, 72), (1440, 220, 82), (2160, 180, 72),
                    (2400, 220, 84), (3360, 220, 80)]
        for off, ln, v in hits:
            for p in notes:
                put(tr, t + off, ln, p, v)


def make_arp(tr):
    for b in range(BARS):
        t = b * BAR
        sec = section(b)
        if sec == "intro":
            continue
        chord = CHORDS[b % 8][1]
        tones = [chord[0], chord[1], chord[2], chord[3],
                 chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[3] + 12]
        if sec == "build" and b < 12:
            for i in range(8):
                idx = ARP_ORDER[i * 2]
                put(tr, t + i * 480, 180, tones[idx], 72 if i % 2 == 0 else 58)
        elif sec == "break":
            for i in range(8):
                idx = ARP_ORDER[i * 2]
                put(tr, t + i * 480, 180, tones[idx], 64 if i % 2 == 0 else 52)
        else:
            base = {"build": 68, "main": 82, "final": 86}[sec]
            for step in range(16):
                idx = ARP_ORDER[step]
                v = base if step % 4 == 0 else (base - 16 if step % 2 == 0 else base - 26)
                put(tr, t + step * 240, 160, tones[idx], v)


def make_bell(tr):
    for b in range(BARS):
        t = b * BAR
        chord = CHORDS[b % 8][1]
        sec = section(b)
        if sec == "intro":
            if b % 2 == 0:
                put(tr, t, 2880, chord[3] + 12, 72)
        elif sec == "build":
            if b % 2 == 0:
                put(tr, t, 1440, chord[3] + 12, 74)
            else:
                put(tr, t + 1920, 1440, chord[2] + 12, 68)
        elif sec == "main":
            if b in (16, 20, 24, 28):
                put(tr, t, 1920, chord[3] + 12, 80)
            if b in (18, 22, 26, 30):
                put(tr, t + 1920, 960, chord[2] + 12, 66)
        elif sec == "break":
            if b < 36:
                for off, ln, p in MOTIF_A[b - 32]:
                    put(tr, t + off, ln, p + 12, 64)
            else:
                put(tr, t, 1440, chord[3] + 12, 72)
        elif sec == "final":
            if b in (40, 44):
                put(tr, t, 1920, chord[3] + 12, 82)
            if b in (42, 46):
                put(tr, t + 1920, 960, chord[2] + 12, 68)


def add_motif(tr, start_bar, bars, vel):
    for i, notes in enumerate(bars):
        t = (start_bar + i) * BAR
        for off, ln, pitch in notes:
            put(tr, t + off, ln, pitch, vel)


def build():
    tracks = [
        Track("Drums", 820, pan=1000, reverb=120, delay=0, plugin="builtin:drums"),
        Track("Bass", 760, pan=1000, reverb=0, delay=0, preset="Round Bass", drive=250, duck=500),
        Track("Chords", 600, pan=1120, reverb=300, delay=120, preset="Warm Keys", duck=450),
        Track("Pad", 470, pan=1000, reverb=650, delay=180, preset="Air Pad", duck=700),
        Track("Pluck", 560, pan=820, reverb=320, delay=420, preset="Pluck"),
        Track("Lead", 720, pan=1000, reverb=380, delay=320, preset="Saw Lead"),
        Track("Arp", 520, pan=1180, reverb=280, delay=350, preset="Muted Pluck", duck=250),
        Track("Bell", 460, pan=880, reverb=600, delay=380, preset="Bell"),
    ]
    drums, bass, chords, pad, pluck, lead, arp, bell = tracks
    make_drums(drums)
    make_bass(bass)
    make_chords(chords)
    make_pad(pad)
    make_pluck(pluck)
    add_motif(lead, 16, MOTIF_A, 94)
    add_motif(lead, 24, MOTIF_B, 96)
    add_motif(lead, 40, MOTIF_C, 98)
    make_arp(arp)
    make_bell(bell)
    return tracks


def check_automation():
    for target, pts in AUTOMATION:
        assert 0 <= target < 96 and target // 6 < len(TRACK_NAMES), target
        assert 1 <= len(pts) <= 256
        assert pts[0][0] >= 0
        for (a, va), (b, vb) in zip(pts, pts[1:]):
            assert b > a
        for _, v in pts:
            assert 0 <= v <= 1000


TRACK_NAMES = ["Drums", "Bass", "Chords", "Pad", "Pluck", "Lead", "Arp", "Bell"]


def check(tracks):
    assert 120 <= BPM <= 124
    assert BARS == 48 and TOTAL == 48 * 4 * PPQ
    check_automation()
    assert MASTER == 700
    assert [t.name for t in tracks] == ["Drums", "Bass", "Chords", "Pad", "Pluck", "Lead", "Arp", "Bell"]

    # The progression is in the key and moves smoothly between voicings.
    for _, chord in CHORDS:
        assert all(p % 12 in SCALE for p in chord)
    for i in range(len(CHORDS)):
        a = sorted(CHORDS[i][1])
        b = sorted(CHORDS[(i + 1) % len(CHORDS)][1])
        assert all(abs(x - y) <= 5 for x, y in zip(a, b)), (CHORDS[i][0], CHORDS[(i + 1) % len(CHORDS)][0])

    for t in tracks:
        assert 450 <= t.level <= 850, (t.name, t.level)
        assert 0 <= t.pan <= 2000, (t.name, t.pan)
        assert 0 <= t.reverb <= 1000 and 0 <= t.delay <= 1000, t.name
        assert 0 < len(t.notes) <= MAX_NOTES, (t.name, len(t.notes))
        if t.name == "Drums":
            assert t.plugin == "builtin:drums" and t.preset is None
        else:
            assert t.plugin is None and t.preset in PRESETS
            params = PRESETS[t.preset]
            assert len(params) == 24 and all(0 <= v <= 1000 for v in params), t.name
        by_pitch = {}
        for start, ln, pitch, vel in t.notes:
            assert 0 <= start and ln >= 1 and start + ln <= TOTAL, (t.name, start, ln)
            assert 0 <= pitch <= 127 and 1 <= vel <= 127, (t.name, pitch, vel)
            if t.name == "Drums":
                assert pitch in DRUMS, (t.name, pitch)
            else:
                assert pitch % 12 in SCALE, (t.name, pitch)
            by_pitch.setdefault(pitch, []).append((start, start + ln))
        for pitch, spans in by_pitch.items():
            spans.sort()
            for (a0, a1), (b0, _) in zip(spans, spans[1:]):
                assert b0 >= a1, (t.name, pitch, a0, a1, b0)
        events = []
        for start, ln, _, _ in t.notes:
            events.append((start, 1))
            events.append((start + ln, -1))
        events.sort(key=lambda e: (e[0], e[1]))
        active = peak = 0
        for _, delta in events:
            active += delta
            peak = max(peak, active)
        assert 1 <= peak <= MAX_AT_ONCE, (t.name, peak)

    # Every bar has the pad's four voices, so the song covers all 48 bars.
    pad = tracks[3]
    for b in range(BARS):
        assert sum(1 for n in pad.notes if n[0] == b * BAR) == 4, b
    assert min(n[0] for t in tracks for n in t.notes) == 0
    assert max(n[0] + n[1] for t in tracks for n in t.notes) == TOTAL

    # A snare fill closes every 8-bar group.
    drums = tracks[0]
    for end in (7, 15, 23, 31, 39, 47):
        lo, hi = end * BAR, (end + 1) * BAR
        assert any(n[2] == 38 and lo <= n[0] < hi for n in drums.notes), end


def write(tracks, path):
    lines = ["vein 5", f"bpm {BPM}", f"loop {TOTAL}", f"master {MASTER}", "scale A Minor"]
    for target, pts in AUTOMATION:
        lines.append(f"curve {target} " + " ".join(f"{t} {v}" for t, v in pts))
    for t in tracks:
        lines.append(f"track {t.name}")
        lines.append(f"level {t.level}")
        if t.pan != 1000:
            lines.append(f"pan {t.pan}")
        if t.reverb > 0:
            lines.append(f"reverb {t.reverb}")
        if t.delay > 0:
            lines.append(f"delay {t.delay}")
        if t.drive > 0:
            lines.append(f"drive {t.drive}")
        if t.duck > 0:
            lines.append(f"duck {t.duck}")
        if t.plugin:
            lines.append(f"plugin {t.plugin}")
        if t.preset:
            lines.append("params " + " ".join(str(v) for v in PRESETS[t.preset]))
        for start, ln, pitch, vel in sorted(t.notes, key=lambda n: (n[0], n[2])):
            lines.append(f"note {start} {ln} {pitch} {vel}")
    lines.append("")
    text = "\n".join(lines)
    read_back(text, tracks)
    path.write_text(text)


def read_back(text, tracks):
    """Parses the text it just made, so a broken line cannot go out unnoticed."""
    head = {}
    seen = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        w = line.split(" ")
        if w[0] == "vein":
            assert len(w) == 2 and w[1] == "5"
        elif w[0] == "bpm":
            head["bpm"] = float(w[1])
        elif w[0] == "loop":
            head["loop"] = int(w[1])
        elif w[0] == "master":
            head["master"] = int(w[1])
        elif w[0] == "scale":
            assert line == "scale A Minor"
        elif w[0] == "curve":
            assert len(w) >= 4 and len(w) % 2 == 0
            target = int(w[1])
            want = dict(AUTOMATION)[target]
            got = [(int(w[k]), int(w[k + 1])) for k in range(2, len(w), 2)]
            assert got == want, (target, got)
        elif w[0] == "track":
            seen.append({"name": line[6:], "notes": [], "params": None, "plugin": None})
        elif w[0] == "params":
            seen[-1]["params"] = [int(x) for x in w[1:]]
        elif w[0] == "plugin":
            seen[-1]["plugin"] = line[7:]
        elif w[0] == "note":
            assert len(w) == 5
            seen[-1]["notes"].append(tuple(int(x) for x in w[1:]))
        elif w[0] in ("level", "pan", "reverb", "delay", "drive", "duck"):
            assert len(w) == 2 and 0 <= int(w[1]) <= 2000
        else:
            raise AssertionError(line)
    assert head["bpm"] == BPM and head["loop"] == TOTAL and head["master"] == MASTER
    assert len(seen) == len(tracks)
    for got, want in zip(seen, tracks):
        assert got["name"] == want.name
        assert got["plugin"] == want.plugin
        if want.preset:
            assert got["params"] == PRESETS[want.preset]
        else:
            assert got["params"] is None
        want_notes = sorted(want.notes, key=lambda n: (n[0], n[2]))
        assert got["notes"] == want_notes


def main():
    tracks = build()
    check(tracks)
    out = Path(__file__).resolve().parent / "demo.vein"
    write(tracks, out)
    print(f"wrote {out} ({sum(len(t.notes) for t in tracks)} notes)")


if __name__ == "__main__":
    main()
