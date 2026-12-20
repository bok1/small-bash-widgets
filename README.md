# small-bash-widgets

A collection of sleek, self-contained terminal & Linux desktop micro-widgets.

---

## Widgets

### `mic-tui` — Full-Screen TrueColor Mic Quality & Room Placement Analyzer

A `btop`-inspired full-screen terminal audio studio for **PipeWire** microphones (tuned for the **RØDE NT-USB**, works with any PipeWire mic + **EasyEffects** A/B monitoring).

#### 4 Instant-Switch Views (`1`–`4`)
1. **`[1]` Studio** — Smooth fractional-block Peak/RMS VU bar (`-20` to `-6 dBFS` sweet spot), estimated **LUFS**, live **20 Hz–16 kHz** log FFT spectrum, scrolling dBFS level history, plosive `POP!` detector, and live **Audio Quality Grade (`A+`–`D`)**.
2. **`[2]` Room Radar** — High-res 2×4 Braille **Top-Down Cardioid Desk Map** showing pickup lobe, **180° Keyboard/PC Null Zone**, live distance/angle dot, recommended **`◎ TARGET`** spot, a **1-Clap RT60 Room Echo Test (`[C]`)**, and a live **`WHERE TO PLACE YOUR MIC`** 3-step checklist.
3. **`[3]` Spectrogram** — Half-block 24-bit TrueColor **Waterfall Heat-Map** (`20 Hz–16 kHz`) paired with a live **Braille Oscilloscope** waveform.
4. **`[4]` Recorder & A/B** — Full-length WAV recorder (`~/Recordings/`) plus a **Take A vs. Take B Placement Comparator** with automatic SNR/LUFS/Rumble/Clarity scoring and instant back-to-back playback.

#### Companion Tools Included
- `rode-mic-test` — Compact GTK3 floating desktop widget with live meter, quality metrics, gain slider, and 4s record/playback.
- `mic-tui/presets/RODE-NT-USB-Studio.json` — EasyEffects 7.x input preset (`80 Hz High-Pass` + `RNNoise` + gentle `3:1 Compressor` + `-1.5 dB Limiter`).

---

### `cam-tui` — Full-Screen TrueColor & Kitty-HD Terminal Webcam Studio

A live **30 fps 720p HD** V4L2 camera widget powered by `ffmpeg` + `numpy` + `Pillow` (zero OpenCV needed). Automatically uses the **Kitty Graphics Protocol** for true crisp pixel video inside `kitty` (run `cam-tui --kitty` from any terminal to pop open the HD Kitty viewport!).

#### 4 Instant-Switch Views (`1`–`4`)
1. **`[1]` HD Video** — Full-window native Kitty HD pixels (or 24-bit half-block fallback) with optional Rule-of-Thirds & eye-line framing grid (`[G]`).
2. **`[2]` Studio Coach** — Live preview + real-time **Camera Quality Grade (`A+`–`D`)**, Face Exposure, Backlight detector, Left/Right lighting balance, Laplacian Sharpness, White Balance, live Exposure Histogram, and lighting/framing tips.
3. **`[3]` Color ASCII** — Retro TrueColor luminance ASCII art camera feed.
4. **`[4]` Neon Edge** — High-res 2×4 Braille Sobel edge vision.

#### Hotkeys (`cam-tui`)
| Key | Action |
|---|---|
| `1` – `4` | Switch live view (TrueColor HD / Studio Coach / Color ASCII / Neon Edge) |
| `Space` | Save full-res PNG snapshot to `~/Pictures/` |
| `V` | Start/Stop MP4 video recording to `~/Videos/` |
| `G` / `M` | Toggle Rule-of-Thirds eye-line grid / Selfie mirror flip |
| `+` / `-` (`↑`/`↓`) | Adjust preview brightness boost |
| `C` | Cycle between `/dev/video*` camera devices |
| `Q` / `Esc` | Quit |

---

### `bam-tui` — Terminal IGV-Lite (BAM / DNA Alignment Viewer)

A fast, zero-`pysam` TrueColor terminal alignment viewer powered by `samtools`.

- **IGV-Style Coverage Track:** Multi-row depth histogram that automatically splits into color-coded allele fractions (`A` green, `C` blue, `G` gold, `T` red) wherever a SNP/variant ≥ 15% appears.
- **Reference / Auto-Consensus + Amino Acid Track (`[A]`):** Shows FASTA reference (via `-r ref.fa`) or live inferred consensus, plus optional codon translation.
- **Packed Read Pileup:** CIGAR-accurate mismatches, deletions (`-`), purple insertions (`I`), splice junctions (`─`), and 3 color modes (`[M]` Strand +/-, Base Quality, MAPQ).
- **Interactive Navigation:** Pan (`←/→`), scroll reads (`↑/↓`), zoom (`+/-` from `1 bp/col` up to `250 bp/col`), move cursor (`[`/`]`), jump between SNPs (`N`/`P`), jump to `contig:pos` (`G`), or pick any contig (`C`).

```bash
bam-tui --demo                         # Built-in realistic demo (SNPs, indels, splice)
bam-tui sample.bam -r reference.fa     # Open your own BAM (+ optional FASTA)
```

---

## Requirements (Ubuntu / PipeWire)

- Linux with **PipeWire** (`pw-cat`, `pw-play`, `wpctl`) and **ffmpeg** (for `cam-tui`)
- Python 3 + `numpy` + `Pillow` (and `python3-gi` + GTK3 for optional `rode-mic-test` GUI)
- Optional: `easyeffects` + `lsp-plugins-lv2` for live filtered A/B comparison

```bash
sudo apt update && sudo apt install -y python3-numpy python3-pil ffmpeg easyeffects lsp-plugins-lv2
```

## Install

```bash
git clone git@github.com:bok1/small-bash-widgets.git
cd small-bash-widgets
chmod +x install.sh
./install.sh
```

Make sure `~/.local/bin` is in your `PATH`, then launch:

```bash
mic-tui
```

## Hotkeys (`mic-tui`)

| Key | Action |
|---|---|
| `1` – `4` | Switch live view (Studio / Room Radar / Spectrogram / Recorder & A/B) |
| `C` | Arm 1-clap **RT60 Room Echo Test** |
| `Space` | 4s quick test & playback (Views 1–3) / Start-Stop full WAV recording (View 4) |
| `A` / `B` | Record 5s **Take A** / **Take B** for side-by-side placement comparison |
| `P` / `O` / `L` | Play **Take A** / **Take B** / **Latest Recording** |
| `+` / `-` (`↑`/`↓`) | Adjust PipeWire mic input gain in 5% steps |
| `T` | Toggle live monitoring between **Raw Mic** and **EasyEffects Mic** |
| `E` | Launch **EasyEffects** and load `RODE-NT-USB-Studio` preset |
| `R` | Reset peaks, clips, and quality stats |
| `Q` / `Esc` | Quit |
