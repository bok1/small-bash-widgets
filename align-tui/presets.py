"""Ultrawide & multi-window layout presets, optimal role/spatial matching,
custom preset persistence, and multi-level Undo stack for align-tui.
"""

from __future__ import annotations

import json
import math
import os
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from x11_wm import WindowInfo, WorkArea


CONFIG_DIR = Path.home() / ".config" / "align-tui"
PRESETS_FILE = CONFIG_DIR / "presets.toml"
UNDO_FILE = CONFIG_DIR / "undo.json"
MAX_UNDO_DEPTH = 20


@dataclass
class Slot:
    label: str
    rx: float      # fractional left in [0, 1]
    ry: float      # fractional top in [0, 1]
    rw: float      # fractional width in (0, 1]
    rh: float      # fractional height in (0, 1]
    role: str = "terminal"  # "terminal" | "browser" | "any"


@dataclass
class Preset:
    name: str
    description: str
    slots: List[Slot]
    builtin: bool = True


# --- Built-in Presets (Fractional, resolution-independent for 5120x1440 / 3840x1080 / 1920x1080) ---

def _grid_slots(cols: int, rows: int, role: str = "terminal") -> List[Slot]:
    out = []
    cw = 1.0 / cols
    ch = 1.0 / rows
    idx = 1
    for c in range(cols):
        for r in range(rows):
            out.append(Slot(f"T{idx}", c * cw, r * ch, cw, ch, role))
            idx += 1
    return out


BUILTIN_PRESETS: List[Preset] = [
    Preset(
        name="command",
        description="Your 8-window Command Center: 2-stack | Browser 75% + Console 25% | 2-stack | 2-stack",
        slots=[
            # Col 1 (0.00 -> 0.23): 2 stacked terminals
            Slot("Left Top", 0.00, 0.00, 0.23, 0.54, "terminal"),
            Slot("Left Bot", 0.00, 0.54, 0.23, 0.46, "terminal"),
            # Col 2 (0.23 -> 0.56): Hero Browser (75%) + Wide Console underneath (25%)
            Slot("Browser", 0.23, 0.00, 0.33, 0.75, "browser"),
            Slot("Console", 0.23, 0.75, 0.33, 0.25, "terminal"),
            # Col 3 (0.56 -> 0.78): 2 stacked terminals
            Slot("Mid-R Top", 0.56, 0.00, 0.22, 0.52, "terminal"),
            Slot("Mid-R Bot", 0.56, 0.52, 0.22, 0.48, "terminal"),
            # Col 4 (0.78 -> 1.00): 2 stacked terminals
            Slot("Far-R Top", 0.78, 0.00, 0.22, 0.52, "terminal"),
            Slot("Far-R Bot", 0.78, 0.52, 0.22, 0.48, "terminal"),
        ],
    ),
    Preset(
        name="focus",
        description="6-window Focus Center: 2-stack Left | Wide Browser 75% + Console 25% | 2-stack Right",
        slots=[
            Slot("Left Top", 0.00, 0.00, 0.25, 0.52, "terminal"),
            Slot("Left Bot", 0.00, 0.52, 0.25, 0.48, "terminal"),
            Slot("Browser", 0.25, 0.00, 0.50, 0.75, "browser"),
            Slot("Console", 0.25, 0.75, 0.50, 0.25, "terminal"),
            Slot("Right Top", 0.75, 0.00, 0.25, 0.52, "terminal"),
            Slot("Right Bot", 0.75, 0.52, 0.25, 0.48, "terminal"),
        ],
    ),
    Preset(
        name="cockpit",
        description="4-window Coop Cockpit: Left Tall | Center Hero 50% | Right 2-stack",
        slots=[
            Slot("Left", 0.00, 0.00, 0.25, 1.00, "terminal"),
            Slot("Center", 0.25, 0.00, 0.50, 1.00, "any"),
            Slot("Right Top", 0.75, 0.00, 0.25, 0.52, "terminal"),
            Slot("Right Bot", 0.75, 0.52, 0.25, 0.48, "terminal"),
        ],
    ),
    Preset(
        name="grid8",
        description="4 x 2 Pure Terminal Wall (8 equal tiles)",
        slots=_grid_slots(4, 2, "terminal"),
    ),
    Preset(
        name="grid6",
        description="3 x 2 Pure Terminal Wall (6 equal tiles)",
        slots=_grid_slots(3, 2, "terminal"),
    ),
    Preset(
        name="grid4",
        description="2 x 2 Equal Grid (4 tiles)",
        slots=_grid_slots(2, 2, "terminal"),
    ),
    Preset(
        name="cols4",
        description="4 Full-Height Columns (25% each)",
        slots=_grid_slots(4, 1, "terminal"),
    ),
    Preset(
        name="cols3",
        description="3 Full-Height Columns (33% each)",
        slots=_grid_slots(3, 1, "terminal"),
    ),
    Preset(
        name="hero",
        description="3 Columns Center Focus (25% | 50% | 25%)",
        slots=[
            Slot("Left", 0.00, 0.00, 0.25, 1.00, "terminal"),
            Slot("Center", 0.25, 0.00, 0.50, 1.00, "any"),
            Slot("Right", 0.75, 0.00, 0.25, 1.00, "terminal"),
        ],
    ),
    Preset(
        name="split2",
        description="2 Full-Height Halves (50% | 50%)",
        slots=_grid_slots(2, 1, "any"),
    ),
    Preset(
        name="auto",
        description="Smart Auto-Fit: adapts dynamically to open windows (+ Browser if open)",
        slots=[],  # computed dynamically in resolve_preset()
    ),
]


def load_custom_presets() -> List[Preset]:
    if not PRESETS_FILE.exists():
        return []
    try:
        data = tomllib.loads(PRESETS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []
    out: List[Preset] = []
    for name, entry in data.items():
        if not isinstance(entry, dict) or "slots" not in entry:
            continue
        slots = []
        for idx, s in enumerate(entry["slots"], 1):
            slots.append(
                Slot(
                    label=str(s.get("label", f"Slot {idx}")),
                    rx=float(s["rx"]),
                    ry=float(s["ry"]),
                    rw=float(s["rw"]),
                    rh=float(s["rh"]),
                    role=str(s.get("role", "any")),
                )
            )
        if slots:
            out.append(
                Preset(
                    name=str(name),
                    description=str(entry.get("description", f"Custom preset ({len(slots)} slots)")),
                    slots=slots,
                    builtin=False,
                )
            )
    return out


def all_presets() -> List[Preset]:
    customs = load_custom_presets()
    custom_names = {p.name for p in customs}
    # Custom presets override built-ins of same name if user explicitly saved over one
    base = [p for p in BUILTIN_PRESETS if p.name not in custom_names]
    return base + customs


def get_preset(name: str) -> Optional[Preset]:
    key = name.strip().lower()
    for p in all_presets():
        if p.name.lower() == key:
            return p
    return None


def _write_custom_presets_toml(presets: List[Preset]):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# align-tui custom saved desktop presets (fractional 0.0..1.0 of workarea)\n"]
    for p in presets:
        safe_desc = p.description.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'["{p.name}"]\n')
        lines.append(f'description = "{safe_desc}"\n')
        for s in p.slots:
            safe_lbl = s.label.replace("\\", "\\\\").replace('"', '\\"')
            lines.append(
                f'[[ "{p.name}".slots ]]\n'
                f'label = "{safe_lbl}"\n'
                f'role = "{s.role}"\n'
                f'rx = {s.rx:.4f}\n'
                f'ry = {s.ry:.4f}\n'
                f'rw = {s.rw:.4f}\n'
                f'rh = {s.rh:.4f}\n'
            )
        lines.append("\n")
    PRESETS_FILE.write_text("".join(lines), encoding="utf-8")


def save_current_as_preset(name: str, windows: List[WindowInfo], wa: WorkArea, description: str = "") -> Preset:
    clean_name = "".join(c for c in name.strip() if c.isalnum() or c in "-_")
    if not clean_name:
        raise ValueError("Preset name must contain letters, digits, '-' or '_'")
    if not windows:
        raise ValueError("No visible windows to snapshot")

    # Sort left->right, top->bottom for readable slot ordering
    ordered = sorted(windows, key=lambda w: (round((w.ox - wa.x) / max(1, wa.w) * 6), w.oy))
    slots: List[Slot] = []
    for idx, w in enumerate(ordered, 1):
        rx = max(0.0, min(0.95, (w.ox - wa.x) / max(1, wa.w)))
        ry = max(0.0, min(0.95, (w.oy - wa.y) / max(1, wa.h)))
        rw = max(0.05, min(1.0 - rx, w.ow / max(1, wa.w)))
        rh = max(0.05, min(1.0 - ry, w.oh / max(1, wa.h)))
        lbl = w.title[:16].strip() or f"{w.role.title()} {idx}"
        slots.append(Slot(label=lbl, rx=rx, ry=ry, rw=rw, rh=rh, role=w.role))

    desc = description or f"Saved {len(slots)}-window layout ({wa.w}x{wa.h})"
    new_preset = Preset(name=clean_name, description=desc, slots=slots, builtin=False)

    existing = [p for p in load_custom_presets() if p.name != clean_name]
    existing.append(new_preset)
    _write_custom_presets_toml(existing)
    return new_preset


def delete_custom_preset(name: str) -> bool:
    existing = load_custom_presets()
    kept = [p for p in existing if p.name != name]
    if len(kept) == len(existing):
        return False
    _write_custom_presets_toml(kept)
    return True


def resolve_auto_slots(windows: List[WindowInfo]) -> List[Slot]:
    """Build a smart layout matching the exact count & roles of open windows."""
    n = len(windows)
    has_browser = any(w.role == "browser" for w in windows)
    if n <= 1:
        # Single window centered at comfortable 16:9-ish width on ultrawide
        return [Slot("Center", 0.25, 0.00, 0.50, 1.00, "any")]
    if n == 2:
        return _grid_slots(2, 1, "any")
    if n == 3:
        if has_browser:
            return [
                Slot("Left", 0.00, 0.00, 0.25, 1.00, "terminal"),
                Slot("Browser", 0.25, 0.00, 0.50, 1.00, "browser"),
                Slot("Right", 0.75, 0.00, 0.25, 1.00, "terminal"),
            ]
        return _grid_slots(3, 1, "terminal")
    if n == 4:
        if has_browser:
            return [
                Slot("Left", 0.00, 0.00, 0.25, 1.00, "terminal"),
                Slot("Browser", 0.25, 0.00, 0.50, 1.00, "browser"),
                Slot("Right Top", 0.75, 0.00, 0.25, 0.52, "terminal"),
                Slot("Right Bot", 0.75, 0.52, 0.25, 0.48, "terminal"),
            ]
        return _grid_slots(4, 1, "terminal")
    if n <= 6:
        if has_browser:
            return get_preset("focus").slots
        return _grid_slots(3, 2, "terminal")
    if n <= 8:
        if has_browser:
            return get_preset("command").slots
        return _grid_slots(4, 2, "terminal")
    # 9+ windows: balanced columns x 2 rows
    cols = math.ceil(n / 2)
    return _grid_slots(cols, 2, "any")


def filter_windows(windows: List[WindowInfo], scope: str, preset: Preset) -> List[WindowInfo]:
    """Filter which open windows participate in alignment.

    scope:
      - 'smart': terminals + browser (if preset has a browser/any slot or is 'auto')
      - 'terms': terminals only
      - 'all':   all visible non-minimized windows
    """
    if scope == "all":
        return list(windows)
    if scope == "terms":
        return [w for w in windows if w.role == "terminal"]
    # smart
    wants_browser = (preset.name == "auto") or any(s.role in ("browser", "any") for s in preset.slots)
    if wants_browser:
        return [w for w in windows if w.role in ("terminal", "browser")]
    return [w for w in windows if w.role == "terminal"]


def slot_to_pixels(slot: Slot, wa: WorkArea, gap: int) -> Tuple[int, int, int, int]:
    """Convert fractional slot to exact outer pixel box (ox, oy, ow, oh) with uniform gap.

    When gap == 0 ('close'): tiles touch edge-to-edge filling the full workarea.
    When gap > 0  ('space'): outer edges have `gap` px margin and adjacent interior tiles
                             have exact `gap` px gutter between them.
    """
    g = max(0, int(gap))
    if g == 0:
        x0 = wa.x + int(round(slot.rx * wa.w))
        y0 = wa.y + int(round(slot.ry * wa.h))
        x1 = wa.x + int(round((slot.rx + slot.rw) * wa.w))
        y1 = wa.y + int(round((slot.ry + slot.rh) * wa.h))
        return (x0, y0, max(120, x1 - x0), max(80, y1 - y0))

    # Reserve half-gap around the inner canvas so every outer margin = g and every shared edge = g
    half = g / 2.0
    ix = wa.x + half
    iy = wa.y + half
    iw = max(200.0, wa.w - g)
    ih = max(160.0, wa.h - g)

    x0 = int(round(ix + slot.rx * iw + half))
    y0 = int(round(iy + slot.ry * ih + half))
    x1 = int(round(ix + (slot.rx + slot.rw) * iw - half))
    y1 = int(round(iy + (slot.ry + slot.rh) * ih - half))
    return (x0, y0, max(120, x1 - x0), max(80, y1 - y0))


# --- Optimal Minimum-Cost Bipartite Matching (Hungarian Algorithm, pure Python) ---

def _hungarian(cost: List[List[float]]) -> List[int]:
    """Return column index assigned to each row in an n x m (n <= m) cost matrix."""
    n = len(cost)
    m = len(cost[0]) if n else 0
    u = [0.0] * (n + 1)
    v = [0.0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    ans = [-1] * n
    for j in range(1, m + 1):
        if p[j] != 0:
            ans[p[j] - 1] = j - 1
    return ans


def match_windows_to_slots(
    windows: List[WindowInfo],
    slots: List[Slot],
    wa: WorkArea,
    gap: int,
    rotate: int = 0,
) -> List[Tuple[WindowInfo, Slot, Tuple[int, int, int, int]]]:
    """Assign each window to its optimal slot minimizing movement + respecting roles.

    Returns list of (window, slot, (ox, oy, ow, oh)).
    If there are more windows than slots, extra windows wrap cleanly onto overflow slots.
    """
    if not windows or not slots:
        return []

    slot_boxes = [slot_to_pixels(s, wa, gap) for s in slots]
    slot_centers = [(b[0] + b[2] * 0.5, b[1] + b[3] * 0.5) for b in slot_boxes]
    diag = math.hypot(wa.w, wa.h) or 1.0

    # If more windows than slots, pick the best subset for the slots first, then stack extras
    n_win = len(windows)
    n_slot = len(slots)

    def pair_cost(w: WindowInfo, si: int) -> float:
        s = slots[si]
        wx_c, wy_c = w.center
        sx_c, sy_c = slot_centers[si]
        dist = math.hypot(wx_c - sx_c, wy_c - sy_c) / diag  # normalized [0, ~1]
        # Role alignment penalty (strongly keeps browsers in browser slots & terminals in terminal slots)
        role_pen = 0.0
        if s.role == "browser":
            role_pen = 0.0 if w.role == "browser" else 8.0
        elif s.role == "terminal":
            role_pen = 0.0 if w.role == "terminal" else (6.0 if w.role == "browser" else 1.5)
        else:  # "any"
            role_pen = 0.0
        return dist + role_pen

    if n_win <= n_slot:
        cost = [[pair_cost(w, si) for si in range(n_slot)] for w in windows]
        assigned_slots = _hungarian(cost)
        pairs = [(windows[i], assigned_slots[i]) for i in range(n_win)]
    else:
        # Transpose: match each slot to its closest window
        cost = [[pair_cost(windows[wi], si) for wi in range(n_win)] for si in range(n_slot)]
        assigned_wins = _hungarian(cost)
        used_w = set(assigned_wins)
        pairs = [(windows[assigned_wins[si]], si) for si in range(n_slot)]
        # Overflow windows wrap cleanly onto terminal slots
        term_slots = [i for i, s in enumerate(slots) if s.role != "browser"] or list(range(n_slot))
        extra_i = 0
        for wi, w in enumerate(windows):
            if wi not in used_w:
                pairs.append((w, term_slots[extra_i % len(term_slots)]))
                extra_i += 1

    # Apply optional terminal rotation (rotates terminal windows among their assigned terminal slots)
    if rotate != 0:
        term_indices = [idx for idx, (w, si) in enumerate(pairs) if w.role == "terminal" and slots[si].role != "browser"]
        if len(term_indices) > 1:
            term_slots_ordered = sorted(
                [pairs[idx][1] for idx in term_indices],
                key=lambda si: (round(slots[si].rx * 10), slots[si].ry),
            )
            slot_pos = {si: k for k, si in enumerate(term_slots_ordered)}
            m = len(term_slots_ordered)
            for idx in term_indices:
                w, si = pairs[idx]
                new_si = term_slots_ordered[(slot_pos[si] + rotate) % m]
                pairs[idx] = (w, new_si)

    # Sort output by slot order for clean display
    pairs.sort(key=lambda item: item[1])
    return [(w, slots[si], slot_boxes[si]) for w, si in pairs]


# --- Multi-Level Undo Stack ---

def load_undo_stack() -> List[dict]:
    if not UNDO_FILE.exists():
        return []
    try:
        data = json.loads(UNDO_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def push_undo_snapshot(windows: List[WindowInfo], label: str) -> int:
    """Save current outer geometry of all windows before moving them."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    stack = load_undo_stack()
    entry = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "label": label,
        "windows": [
            {
                "wid": w.wid,
                "title": w.title,
                "wm_class": w.wm_class,
                "ox": w.ox,
                "oy": w.oy,
                "ow": w.ow,
                "oh": w.oh,
                "maximized": w.maximized,
            }
            for w in windows
        ],
    }
    stack.append(entry)
    stack = stack[-MAX_UNDO_DEPTH:]
    UNDO_FILE.write_text(json.dumps(stack, indent=2), encoding="utf-8")
    return len(stack)


def pop_undo_snapshot() -> Optional[dict]:
    stack = load_undo_stack()
    if not stack:
        return None
    entry = stack.pop()
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    UNDO_FILE.write_text(json.dumps(stack, indent=2), encoding="utf-8")
    return entry
