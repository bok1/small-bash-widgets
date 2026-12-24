"""Pure-Python X11 / EWMH window manager client via ctypes (libX11.so.6).

Zero external dependencies (no wmctrl / xdotool required).
Works seamlessly on MATE (marco), XFCE (xfwm4), Openbox, i3, KDE/KWin, GNOME/X11.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# --- X11 Constants ---
AnyPropertyType = 0
XA_ATOM = 4
XA_CARDINAL = 6
XA_STRING = 31
XA_WM_NAME = 39
XA_WM_CLASS = 67
XA_WM_NORMAL_HINTS = 40

ClientMessage = 33
SubstructureRedirectMask = 1 << 20
SubstructureNotifyMask = 1 << 19

# _NET_WM_STATE actions
_NET_WM_STATE_REMOVE = 0
_NET_WM_STATE_ADD = 1

# _NET_MOVERESIZE_WINDOW flags: NorthWestGravity (1) | X(8) | Y(9) | W(10) | H(11) | Source=Pager(2<<12)
MOVERESIZE_FLAGS = 1 | (1 << 8) | (1 << 9) | (1 << 10) | (1 << 11) | (2 << 12)

# WM_SIZE_HINTS bit flags
PMinSize = 1 << 4
PResizeInc = 1 << 6
PBaseSize = 1 << 8

TERMINAL_CLASSES = {
    "mate-terminal",
    "kitty",
    "alacritty",
    "gnome-terminal",
    "gnome-terminal-server",
    "xfce4-terminal",
    "wezterm",
    "org.wezfurlong.wezterm",
    "terminator",
    "tilix",
    "konsole",
    "xterm",
    "uxterm",
    "urxvt",
    "rxvt",
    "foot",
    "ghostty",
    "st",
    "st-256color",
    "sakura",
    "lxterminal",
    "qterminal",
}

BROWSER_CLASSES = {
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "firefox",
    "firefox-esr",
    "navigator",
    "brave-browser",
    "vivaldi-stable",
    "zen",
    "opera",
    "epiphany",
    "microsoft-edge",
}

IGNORE_CLASSES = {
    "mate-panel",
    "desktop_window",
    "xfce4-panel",
    "xfdesktop",
    "plank",
    "polybar",
    "conky",
    "rofi",
    "dmenu",
    "albert",
    "ulauncher",
}


# --- ctypes X11 Structures ---

class XClientMessageData(ctypes.Union):
    _fields_ = [
        ("b", ctypes.c_char * 20),
        ("s", ctypes.c_short * 10),
        ("l", ctypes.c_long * 5),
    ]


class XClientMessageEvent(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("serial", ctypes.c_ulong),
        ("send_event", ctypes.c_int),
        ("display", ctypes.c_void_p),
        ("window", ctypes.c_ulong),
        ("message_type", ctypes.c_ulong),
        ("format", ctypes.c_int),
        ("data", XClientMessageData),
    ]


class XEvent(ctypes.Union):
    _fields_ = [
        ("type", ctypes.c_int),
        ("xclient", XClientMessageEvent),
        ("pad", ctypes.c_long * 24),
    ]


class XAspect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int)]


class XSizeHints(ctypes.Structure):
    _fields_ = [
        ("flags", ctypes.c_long),
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("width", ctypes.c_int),
        ("height", ctypes.c_int),
        ("min_width", ctypes.c_int),
        ("min_height", ctypes.c_int),
        ("max_width", ctypes.c_int),
        ("max_height", ctypes.c_int),
        ("width_inc", ctypes.c_int),
        ("height_inc", ctypes.c_int),
        ("min_aspect", XAspect),
        ("max_aspect", XAspect),
        ("base_width", ctypes.c_int),
        ("base_height", ctypes.c_int),
        ("win_gravity", ctypes.c_int),
    ]


@dataclass
class WorkArea:
    x: int
    y: int
    w: int
    h: int


@dataclass
class WindowInfo:
    wid: int
    title: str
    wm_class: str          # instance name (lowercased)
    wm_class_full: str     # "instance, Class"
    role: str              # "terminal" | "browser" | "other"
    desktop: int
    hidden: bool
    maximized: bool
    # Outer frame bounds (including WM titlebar/borders)
    ox: int
    oy: int
    ow: int
    oh: int
    # Client bounds
    cx: int
    cy: int
    cw: int
    ch: int
    # Frame extents (left, right, top, bottom)
    ext_l: int
    ext_r: int
    ext_t: int
    ext_b: int
    # Size increment hints (for character-grid terminals like mate-terminal)
    base_w: int = 0
    base_h: int = 0
    inc_w: int = 1
    inc_h: int = 1
    min_w: int = 100
    min_h: int = 60

    @property
    def wid_hex(self) -> str:
        return f"0x{self.wid:07x}"

    @property
    def center(self) -> Tuple[float, float]:
        return (self.ox + self.ow * 0.5, self.oy + self.oh * 0.5)


class X11WM:
    """Fast, read+write EWMH window manager controller using libX11."""

    def __init__(self, display_name: Optional[str] = None):
        lib_path = ctypes.util.find_library("X11") or "libX11.so.6"
        self.x11 = ctypes.CDLL(lib_path)
        self._setup_prototypes()

        disp_arg = display_name.encode() if display_name else None
        self.dpy = self.x11.XOpenDisplay(disp_arg)
        if not self.dpy:
            raise RuntimeError("Could not open X11 display (is DISPLAY set and X11 running?)")

        self.screen = self.x11.XDefaultScreen(self.dpy)
        self.root = self.x11.XRootWindow(self.dpy, self.screen)
        self._atoms: Dict[str, int] = {}

        # Install non-fatal X error handler so racing closed windows never crash us
        self._err_cb_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
        self._err_cb = self._err_cb_type(lambda d, e: 0)
        self.x11.XSetErrorHandler(self._err_cb)

    def _setup_prototypes(self):
        x = self.x11
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XOpenDisplay.restype = ctypes.c_void_p

        x.XCloseDisplay.argtypes = [ctypes.c_void_p]
        x.XCloseDisplay.restype = ctypes.c_int

        x.XDefaultScreen.argtypes = [ctypes.c_void_p]
        x.XDefaultScreen.restype = ctypes.c_int

        x.XRootWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        x.XRootWindow.restype = ctypes.c_ulong

        x.XDisplayWidth.argtypes = [ctypes.c_void_p, ctypes.c_int]
        x.XDisplayWidth.restype = ctypes.c_int

        x.XDisplayHeight.argtypes = [ctypes.c_void_p, ctypes.c_int]
        x.XDisplayHeight.restype = ctypes.c_int

        x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        x.XInternAtom.restype = ctypes.c_ulong

        x.XGetAtomName.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x.XGetAtomName.restype = ctypes.c_void_p

        x.XFree.argtypes = [ctypes.c_void_p]
        x.XFree.restype = ctypes.c_int

        x.XFlush.argtypes = [ctypes.c_void_p]
        x.XFlush.restype = ctypes.c_int

        x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        x.XSync.restype = ctypes.c_int

        x.XGetWindowProperty.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_ulong,
            ctypes.c_long,
            ctypes.c_long,
            ctypes.c_int,
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_void_p),
        ]
        x.XGetWindowProperty.restype = ctypes.c_int

        x.XGetGeometry.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_uint),
            ctypes.POINTER(ctypes.c_uint),
            ctypes.POINTER(ctypes.c_uint),
            ctypes.POINTER(ctypes.c_uint),
        ]
        x.XGetGeometry.restype = ctypes.c_int

        x.XTranslateCoordinates.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_ulong),
        ]
        x.XTranslateCoordinates.restype = ctypes.c_int

        x.XGetWMNormalHints.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.POINTER(XSizeHints),
            ctypes.POINTER(ctypes.c_long),
        ]
        x.XGetWMNormalHints.restype = ctypes.c_int

        x.XSendEvent.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_long,
            ctypes.POINTER(XEvent),
        ]
        x.XSendEvent.restype = ctypes.c_int

        x.XRaiseWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x.XRaiseWindow.restype = ctypes.c_int

        x.XSetErrorHandler.argtypes = [ctypes.c_void_p]
        x.XSetErrorHandler.restype = ctypes.c_void_p

    def close(self):
        if self.dpy:
            self.x11.XCloseDisplay(self.dpy)
            self.dpy = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def atom(self, name: str) -> int:
        if name not in self._atoms:
            self._atoms[name] = int(self.x11.XInternAtom(self.dpy, name.encode(), 0))
        return self._atoms[name]

    def atom_name(self, atom_id: int) -> str:
        ptr = self.x11.XGetAtomName(self.dpy, atom_id)
        if not ptr:
            return ""
        try:
            return ctypes.string_at(ptr).decode("utf-8", errors="replace")
        finally:
            self.x11.XFree(ptr)

    def _get_prop(self, wid: int, prop_atom: int, req_type: int = AnyPropertyType, max_len: int = 4096):
        actual_type = ctypes.c_ulong()
        actual_format = ctypes.c_int()
        nitems = ctypes.c_ulong()
        bytes_after = ctypes.c_ulong()
        prop_ptr = ctypes.c_void_p()

        status = self.x11.XGetWindowProperty(
            self.dpy,
            wid,
            prop_atom,
            0,
            max_len,
            0,
            req_type,
            ctypes.byref(actual_type),
            ctypes.byref(actual_format),
            ctypes.byref(nitems),
            ctypes.byref(bytes_after),
            ctypes.byref(prop_ptr),
        )
        if status != 0 or not prop_ptr.value:
            return None, 0, 0
        try:
            fmt = actual_format.value
            cnt = nitems.value
            if fmt == 8:
                data = ctypes.string_at(prop_ptr.value, cnt)
                return data, fmt, actual_type.value
            if fmt == 32:
                # Xlib always stores format-32 properties as arrays of C `long`!
                arr_t = ctypes.c_ulong * cnt
                vals = list(ctypes.cast(prop_ptr.value, ctypes.POINTER(arr_t)).contents)
                return vals, fmt, actual_type.value
            if fmt == 16:
                arr_t = ctypes.c_ushort * cnt
                vals = list(ctypes.cast(prop_ptr.value, ctypes.POINTER(arr_t)).contents)
                return vals, fmt, actual_type.value
            return None, fmt, actual_type.value
        finally:
            self.x11.XFree(prop_ptr)

    def current_desktop(self) -> int:
        vals, fmt, _ = self._get_prop(self.root, self.atom("_NET_CURRENT_DESKTOP"), XA_CARDINAL, 4)
        if vals and fmt == 32:
            return int(vals[0])
        return 0

    def workarea(self, desktop: Optional[int] = None) -> WorkArea:
        if desktop is None:
            desktop = self.current_desktop()
        vals, fmt, _ = self._get_prop(self.root, self.atom("_NET_WORKAREA"), XA_CARDINAL, 64)
        if vals and fmt == 32 and len(vals) >= 4:
            idx = desktop * 4
            if idx + 3 < len(vals):
                return WorkArea(int(vals[idx]), int(vals[idx + 1]), int(vals[idx + 2]), int(vals[idx + 3]))
            return WorkArea(int(vals[0]), int(vals[1]), int(vals[2]), int(vals[3]))
        sw = int(self.x11.XDisplayWidth(self.dpy, self.screen))
        sh = int(self.x11.XDisplayHeight(self.dpy, self.screen))
        return WorkArea(0, 0, sw, sh)

    def screen_size(self) -> Tuple[int, int]:
        return (
            int(self.x11.XDisplayWidth(self.dpy, self.screen)),
            int(self.x11.XDisplayHeight(self.dpy, self.screen)),
        )

    def _window_title(self, wid: int) -> str:
        data, fmt, _ = self._get_prop(wid, self.atom("_NET_WM_NAME"), self.atom("UTF8_STRING"), 1024)
        if data and fmt == 8:
            return data.decode("utf-8", errors="replace").strip()
        data, fmt, _ = self._get_prop(wid, XA_WM_NAME, AnyPropertyType, 1024)
        if data and fmt == 8:
            return data.decode("utf-8", errors="replace").strip()
        return ""

    def _window_class(self, wid: int) -> Tuple[str, str]:
        data, fmt, _ = self._get_prop(wid, XA_WM_CLASS, XA_STRING, 256)
        if data and fmt == 8:
            parts = [p.decode("utf-8", errors="replace") for p in data.split(b"\x00") if p]
            if len(parts) >= 2:
                return parts[0].lower(), f"{parts[0]}, {parts[1]}"
            if parts:
                return parts[0].lower(), parts[0]
        return "", ""

    def _classify_role(self, cls_inst: str, cls_full: str) -> str:
        tokens = {cls_inst.lower()} | {p.strip().lower() for p in cls_full.split(",") if p.strip()}
        if tokens & TERMINAL_CLASSES:
            return "terminal"
        if tokens & BROWSER_CLASSES:
            return "browser"
        return "other"

    def _window_geometry(self, wid: int) -> Optional[Tuple[int, int, int, int]]:
        root_ret = ctypes.c_ulong()
        x_ret = ctypes.c_int()
        y_ret = ctypes.c_int()
        w_ret = ctypes.c_uint()
        h_ret = ctypes.c_uint()
        bw_ret = ctypes.c_uint()
        d_ret = ctypes.c_uint()
        ok = self.x11.XGetGeometry(
            self.dpy,
            wid,
            ctypes.byref(root_ret),
            ctypes.byref(x_ret),
            ctypes.byref(y_ret),
            ctypes.byref(w_ret),
            ctypes.byref(h_ret),
            ctypes.byref(bw_ret),
            ctypes.byref(d_ret),
        )
        if not ok:
            return None
        abs_x = ctypes.c_int()
        abs_y = ctypes.c_int()
        child = ctypes.c_ulong()
        ok2 = self.x11.XTranslateCoordinates(
            self.dpy,
            wid,
            self.root,
            0,
            0,
            ctypes.byref(abs_x),
            ctypes.byref(abs_y),
            ctypes.byref(child),
        )
        if not ok2:
            return None
        return (abs_x.value, abs_y.value, int(w_ret.value), int(h_ret.value))

    def _size_hints(self, wid: int) -> Tuple[int, int, int, int, int, int]:
        hints = XSizeHints()
        supplied = ctypes.c_long()
        ok = self.x11.XGetWMNormalHints(self.dpy, wid, ctypes.byref(hints), ctypes.byref(supplied))
        if not ok:
            return (0, 0, 1, 1, 100, 60)
        flags = hints.flags
        inc_w = hints.width_inc if (flags & PResizeInc and hints.width_inc > 1) else 1
        inc_h = hints.height_inc if (flags & PResizeInc and hints.height_inc > 1) else 1
        base_w = hints.base_width if (flags & PBaseSize and hints.base_width >= 0) else 0
        base_h = hints.base_height if (flags & PBaseSize and hints.base_height >= 0) else 0
        min_w = hints.min_width if (flags & PMinSize and hints.min_width > 0) else 100
        min_h = hints.min_height if (flags & PMinSize and hints.min_height > 0) else 60
        return (base_w, base_h, inc_w, inc_h, min_w, min_h)

    def list_windows(
        self,
        desktop_only: bool = True,
        include_hidden: bool = False,
    ) -> List[WindowInfo]:
        cur_desk = self.current_desktop()
        vals, fmt, _ = self._get_prop(self.root, self.atom("_NET_CLIENT_LIST"), AnyPropertyType, 2048)
        if not vals or fmt != 32:
            return []

        a_state = self.atom("_NET_WM_STATE")
        a_type = self.atom("_NET_WM_WINDOW_TYPE")
        a_desk = self.atom("_NET_WM_DESKTOP")
        a_ext = self.atom("_NET_FRAME_EXTENTS")

        a_hidden = self.atom("_NET_WM_STATE_HIDDEN")
        a_max_v = self.atom("_NET_WM_STATE_MAXIMIZED_VERT")
        a_max_h = self.atom("_NET_WM_STATE_MAXIMIZED_HORZ")
        a_full = self.atom("_NET_WM_STATE_FULLSCREEN")
        a_skip_t = self.atom("_NET_WM_STATE_SKIP_TASKBAR")

        bad_types = {
            self.atom("_NET_WM_WINDOW_TYPE_DOCK"),
            self.atom("_NET_WM_WINDOW_TYPE_DESKTOP"),
            self.atom("_NET_WM_WINDOW_TYPE_SPLASH"),
            self.atom("_NET_WM_WINDOW_TYPE_MENU"),
            self.atom("_NET_WM_WINDOW_TYPE_NOTIFICATION"),
            self.atom("_NET_WM_WINDOW_TYPE_UTILITY"),
        }

        result: List[WindowInfo] = []
        for wid in vals:
            wid = int(wid)
            wtypes, _, _ = self._get_prop(wid, a_type, XA_ATOM, 16)
            if wtypes and any(int(t) in bad_types for t in wtypes):
                continue

            cls_inst, cls_full = self._window_class(wid)
            if cls_inst in IGNORE_CLASSES:
                continue

            dvals, _, _ = self._get_prop(wid, a_desk, XA_CARDINAL, 4)
            desk = int(dvals[0]) if dvals else cur_desk
            sticky = (desk == 0xFFFFFFFF)
            if desktop_only and not sticky and desk != cur_desk:
                continue

            svals, _, _ = self._get_prop(wid, a_state, XA_ATOM, 32)
            s_set = {int(s) for s in (svals or [])}
            if a_skip_t in s_set:
                continue
            hidden = a_hidden in s_set
            if hidden and not include_hidden:
                continue
            maximized = bool({a_max_v, a_max_h, a_full} & s_set)

            geo = self._window_geometry(wid)
            if geo is None:
                continue
            cx, cy, cw, ch = geo

            evals, _, _ = self._get_prop(wid, a_ext, XA_CARDINAL, 8)
            if evals and len(evals) >= 4:
                el, er, et, eb = int(evals[0]), int(evals[1]), int(evals[2]), int(evals[3])
            else:
                el = er = et = eb = 0

            ox, oy = cx - el, cy - et
            ow, oh = cw + el + er, ch + et + eb
            base_w, base_h, inc_w, inc_h, min_w, min_h = self._size_hints(wid)

            result.append(
                WindowInfo(
                    wid=wid,
                    title=self._window_title(wid),
                    wm_class=cls_inst,
                    wm_class_full=cls_full,
                    role=self._classify_role(cls_inst, cls_full),
                    desktop=desk,
                    hidden=hidden,
                    maximized=maximized,
                    ox=ox,
                    oy=oy,
                    ow=ow,
                    oh=oh,
                    cx=cx,
                    cy=cy,
                    cw=cw,
                    ch=ch,
                    ext_l=el,
                    ext_r=er,
                    ext_t=et,
                    ext_b=eb,
                    base_w=base_w,
                    base_h=base_h,
                    inc_w=inc_w,
                    inc_h=inc_h,
                    min_w=min_w,
                    min_h=min_h,
                )
            )
        return result

    def _send_client_message(self, wid: int, msg_atom: int, data_longs: List[int]):
        ev = XEvent()
        ev.xclient.type = ClientMessage
        ev.xclient.window = wid
        ev.xclient.message_type = msg_atom
        ev.xclient.format = 32
        for i in range(min(5, len(data_longs))):
            ev.xclient.data.l[i] = int(data_longs[i])
        self.x11.XSendEvent(
            self.dpy,
            self.root,
            0,
            SubstructureRedirectMask | SubstructureNotifyMask,
            ctypes.byref(ev),
        )

    def unmaximize(self, wid: int):
        a_state = self.atom("_NET_WM_STATE")
        a_max_v = self.atom("_NET_WM_STATE_MAXIMIZED_VERT")
        a_max_h = self.atom("_NET_WM_STATE_MAXIMIZED_HORZ")
        a_full = self.atom("_NET_WM_STATE_FULLSCREEN")
        self._send_client_message(wid, a_state, [_NET_WM_STATE_REMOVE, a_max_v, a_max_h, 2, 0])
        self._send_client_message(wid, a_state, [_NET_WM_STATE_REMOVE, a_full, 0, 2, 0])

    def move_resize_outer(
        self,
        win: WindowInfo,
        ox: int,
        oy: int,
        ow: int,
        oh: int,
        center_grid_remainder: bool = True,
        align_bottom: bool = False,
    ):
        """Move and resize a window so its OUTER frame fits cleanly in (ox, oy, ow, oh).

        Automatically compensates for _NET_FRAME_EXTENTS and character-cell resize
        increments (e.g. mate-terminal 10x21 cell grid) so windows never overflow
        into neighbors or underneath MATE panels.
        """
        if win.maximized:
            self.unmaximize(win.wid)

        target_cw = max(win.min_w, ow - win.ext_l - win.ext_r)
        target_ch = max(win.min_h, oh - win.ext_t - win.ext_b)

        # Snap down to exact character-cell increment if WM_NORMAL_HINTS specifies PResizeInc
        final_cw = target_cw
        final_ch = target_ch
        if win.inc_w > 1:
            steps_w = max(1, (target_cw - win.base_w) // win.inc_w)
            final_cw = max(win.min_w, win.base_w + steps_w * win.inc_w)
            if final_cw > target_cw and steps_w > 1:
                final_cw -= win.inc_w
        if win.inc_h > 1:
            steps_h = max(1, (target_ch - win.base_h) // win.inc_h)
            final_ch = max(win.min_h, win.base_h + steps_h * win.inc_h)
            if final_ch > target_ch and steps_h > 1:
                final_ch -= win.inc_h

        # Center tiny horizontal cell remainder; keep top row flush-top and bottom row flush-bottom!
        dx = max(0, (target_cw - final_cw) // 2) if center_grid_remainder else 0
        rem_h = max(0, target_ch - final_ch)
        dy = rem_h if align_bottom else 0

        a_mr = self.atom("_NET_MOVERESIZE_WINDOW")
        self._send_client_message(
            win.wid,
            a_mr,
            [MOVERESIZE_FLAGS, int(ox + dx), int(oy + dy), int(final_cw), int(final_ch)],
        )

    def flush_and_sync(self, wait_ms: int = 30):
        self.x11.XFlush(self.dpy)
        self.x11.XSync(self.dpy, 0)
        if wait_ms > 0:
            time.sleep(wait_ms / 1000.0)
