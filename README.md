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

### `bam-tui` — Terminal IGV-Lite (BAM / DNA & dRNA-seq Alignment Viewer)

A fast, zero-`pysam` TrueColor terminal alignment viewer powered by `samtools` — handles multi-GB hg38 **Nanopore direct RNA-seq** & short-read BAMs in ~30 ms.

- **Single BAM or Synchronized 2-BAM Compare Mode:** Pass two BAMs (e.g. `T0.bam T120.bam`) to compare coverage, splicing, and alleles side-by-side with synchronized pan/zoom/cursor!
- **Auto-Discovers Reference FASTA:** Automatically detects the reference FASTA from the BAM `@PG` header (or pass `-r ref.fa`, or fall back to live consensus).
- **IGV-Style Coverage Track:** Accurate depth histogram across all zoom levels (`1 bp/col` up to `1,500 bp/col` / 150 kb gene view) that splits into colored allele fractions (`A` green, `C` blue, `G` gold, `T` red) on SNPs.
- **Spliced Long-Read & Base View:** Teal splice-junction intron bridges (`─`), mismatches, deletions (`-`), purple insertions (`I`), optional amino-acid translation (`[A]`), and 3 color modes (`[M]`: Strand `+/-`, Base Q, MAPQ).
- **Fast Navigation:** Pan (`←/→`), scroll reads (`↑/↓`), zoom (`+/-`), move cursor (`[`/`]`), **`[F]` jump across intergenic deserts to the next expressed gene/locus**, jump SNPs (`N`/`P`), `contig:pos` (`G`), or contig picker (`C`).

```bash
bam-tui --demo                                   # Built-in synthetic demo
bam-tui T0_Ecoli_hg38.bam                        # Single BAM (auto-loads ref FASTA)
bam-tui T0_Ecoli_hg38.bam T120_Ecoli_hg38.bam    # Synchronized 2-BAM T0 vs T120 compare!
```

---

### `render-tui` — Read-Only Live Movie Render Monitor & Kitty HD Previewer

Watches any rendering image sequence (Blender / Molecular Nodes / Manim / etc.) **100% read-only** — zero writes to your project folder, <1% CPU, 0 VRAM.

- **Live Kitty HD Frame Preview (`[1]` Cockpit / `[2]` Full HD):** Displays the newest completed 4K/HD PNG frame directly in Kitty using native pixels (auto-skips mid-write files and caches decoded frames).
- **Storyboard Contact Sheet (`[3]` Storyboard):** Toggle `[M]` between **Scene Timeline** (`3×3` or `4×3` evenly spaced keyframes across your rendering scene) and **All Scenes (`S1`–`S7`)** movie overview; navigate tiles with arrow keys and press `Enter` to inspect any frame in Full HD.
- **Scrub & Flipbook Playback:** Press `←`/`→` to scrub through rendered frames, `Space` to play a live flipbook loop right inside Kitty, or `L` to snap back to live auto-follow.
- **Live GPU / CPU / RAM & Scene ETA Cockpit:** Real-time NVIDIA GPU util/VRAM/power/temp/fan/clocks + CPU/RAM sparklines + active render PID + per-scene progress bars & movie ETA (auto-reads `film/*.toml` if present).

```bash
render-tui /path/to/render_project --kitty
```

---

### `dorado-tui` — Read-Only Live Dorado Basecalling & dRNA Modification Peek Viewer

A 100% read-only TrueColor terminal cockpit for Oxford Nanopore **Dorado** direct-RNA basecalling and modification (`m6A`, `inosine`, `m5C`, `pseU`, `poly(A)`) pipelines — zero GPU/VRAM usage, `<1%` CPU.

- **`[1]` Live Run Cockpit:** Active `dorado basecaller` PID, `.bam.tmp` live write speed (`MB/s`) & intra-file progress bar, per-sample pod5 progress & rolling ETA, live RTX GPU/VRAM/power/temp/clocks, `STOP` sentinel status, and live log tail.
- **`[2]` Live BAM & Read Peek:** Samples reads directly from completed pod5 or aligned BAMs via `samtools` for Braille histograms of read Q-score (`qs`), **poly(A) tail length (`pt`)**, read length (`N50`), and scrollable **5'→3' single-read modification ribbons** decoded from `MM`/`ML` tags.
- **`[3]` Mod-Hit & Volcano Explorer:** Interactive 2×4 Braille volcano plot (`diff` vs `-log10(q)` with `|Δ|≥20%` and `q≤0.05` guides), sortable/searchable differential sites table, and **one-key `[Enter]` / `[B]` jump straight into `bam-tui`** in 2-BAM synchronized compare mode at that exact locus!
- **`[4]` QC & rRNA Ground-Truth Calibration:** Known rRNA cutoff benchmark (`0.6→0.98`), DRACH enrichment bars, T0-vs-T0 negative control noise, donor identity correlation check, and detection power heatmap.
- **Instant Shell Card (`--peek`):** Run `dorado-tui --peek` from your nanopore directory for a crisp one-shot status summary right in your terminal prompt.

```bash
dorado-tui /home/bok1/Desktop/nano          # Full 4-view live TUI (auto-detects drna_mods/)
dorado-tui /home/bok1/Desktop/nano --peek   # Crisp one-shot ANSI summary card in shell
```

---

### `align-tui` — Ultrawide Desktop & Bash Terminal Aligner (X11 / MATE)

Pure-Python + `libX11` (EWMH) desktop & terminal aligner with zero external dependencies (`wmctrl`/`xdotool` not required). Automatically respects MATE panels (`_NET_WORKAREA`), window borders (`_NET_FRAME_EXTENTS`), and character-grid resize increments (`WM_NORMAL_HINTS`) for pixel-straight top/bottom edges.

- **Role-Aware Presets (`command`, `focus`, `cockpit`, `grid8`, `grid6`, `grid4`, `cols4`, `cols3`, `hero`, `split2`, `auto`):** Keeps browsers (`google-chrome`, `firefox`) in hero slots and terminals (`mate-terminal`, `kitty`, `xterm`) in surrounding slots using optimal minimum-distance bipartite matching so windows never scramble.
- **Spaced (`--space`, 8 px) & Flush (`--close`, 0 px) Modes:** Toggle cleanly via CLI or live inside the TUI (`[Space]`, `[C]`, `[G]`).
- **Multi-Step Undo (`align-tui undo` / `[U]`):** Automatically snapshots exact pre-alignment geometry before every move and restores pixel-for-pixel.
- **Custom Presets (`align-tui save <name>`):** Snapshot any hand-arranged desktop layout into `~/.config/align-tui/presets.toml` as resolution-independent fractional ratios.

```bash
align-tui                     # Interactive TrueColor TUI with live desktop blueprint
align-tui command --space     # 8-window Command Center with 8 px gaps
align-tui command --close     # Tight 0 px flush alignment
align-tui undo                # Restore exact previous window positions
align-tui save my-layout      # Save current desktop layout as a reusable preset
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
