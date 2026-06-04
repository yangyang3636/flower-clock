#!/usr/bin/env python3
"""
🌸 Flower Clock — 24-Hour Blooming Clock

A desktop analog clock where each hour displays a real flower that blooms
at that time of day, based on Linnaeus' Flower Clock concept.

Features:
  • 24 distinct flowers, each blooming at its natural hour
  • AM/PM auto-switch on the 12-hour analog face
  • Current-hour flower highlighted with glow
  • Alarm clock — set specific times, daily repeat
  • Countdown timer — presets + custom, with progress ring
  • Close button (top-right ✕)  |  Keyboard shortcuts
  • Frameless, draggable, always-on-top

Shortcuts:
  Ctrl+Q       Quit
  Ctrl+T       Toggle always-on-top
  Ctrl+A       Open alarm panel
  Ctrl+Shift+T Open countdown timer
  Esc          Quit

Run:  python flower_clock.py
"""

import tkinter as tk
from tkinter import messagebox
import math
import time
import winsound

# ═══════════════════════════════════════════════════════════════
#  COLOUR PALETTE
# ═══════════════════════════════════════════════════════════════
BG_CREAM       = "#FFF8F0"
CLOCK_FACE     = "#FFFFFB"
RIM_OUTER      = "#E8D5C4"
RIM_INNER      = "#DCC8B4"
HAND_HOUR      = "#5D4037"
HAND_MINUTE    = "#6D4C41"
HAND_SECOND    = "#E57373"
TEXT_DARK      = "#5D4037"
TEXT_LIGHT     = "#8D6E63"
BTN_BG         = "#F0D8C8"
BTN_HOVER      = "#E57373"
GLOW_COLOR     = "#FFF9C4"

# ═══════════════════════════════════════════════════════════════
#  HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

# Shared RGB helpers — avoid repeated hex-parsing logic
_parse = lambda c: (int(c.lstrip("#")[0:2],16), int(c.lstrip("#")[2:4],16), int(c.lstrip("#")[4:6],16))
_fmt   = lambda r,g,b: f"#{max(0,min(255,int(r))):02x}{max(0,min(255,int(g))):02x}{max(0,min(255,int(b))):02x}"

def darken(hex_color: str, factor: float = 0.80) -> str:
    r, g, b = _parse(hex_color)
    return _fmt(r*factor, g*factor, b*factor)

def lighten(hex_color: str, factor: float = 1.30) -> str:
    r, g, b = _parse(hex_color)
    return _fmt(r*factor, g*factor, b*factor)

def rotate_pt(cx, cy, angle_deg, radius):
    """Point at angle_deg (0=top, clockwise) from centre at distance radius."""
    rad = math.radians(angle_deg - 90)
    return cx + radius * math.cos(rad), cy + radius * math.sin(rad)

def rotate_verts(verts, cx, cy, angle_deg):
    """Rotate list of (x,y) offsets by angle_deg around (cx,cy). Returns flat list."""
    rad = math.radians(angle_deg - 90)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    out = []
    for rx, ry in verts:
        out.append(cx + rx * cos_a - ry * sin_a)
        out.append(cy + rx * sin_a + ry * cos_a)
    return out

# ═══════════════════════════════════════════════════════════════
#  PETAL SHAPE PRIMITIVES  (all point UP, centred near origin)
# ═══════════════════════════════════════════════════════════════

def petal_teardrop(h, w=None):
    """Classic teardrop — roses, camellias."""
    if w is None: w = h * 0.40
    return [
        (0, -h), (w*0.45, -h*0.68), (w, -h*0.18),
        (w*0.72, h*0.20), (0, h*0.44),
        (-w*0.72, h*0.20), (-w, -h*0.18), (-w*0.45, -h*0.68),
    ]

def petal_round(h, w=None):
    """Round, wide petal — daisies, sunflowers."""
    if w is None: w = h * 0.50
    return [
        (0, -h), (w*0.55, -h*0.85), (w, -h*0.40),
        (w, h*0.10), (w*0.50, h*0.35), (0, h*0.42),
        (-w*0.50, h*0.35), (-w, h*0.10), (-w, -h*0.40), (-w*0.55, -h*0.85),
    ]

def petal_pointed(h, w=None):
    """Sharp pointed star-like petal — lilies, morning glories."""
    if w is None: w = h * 0.32
    return [
        (0, -h), (w*0.28, -h*0.55), (w, -h*0.20),
        (w*0.60, h*0.15), (0, h*0.35),
        (-w*0.60, h*0.15), (-w, -h*0.20), (-w*0.28, -h*0.55),
    ]

def petal_lance(h, w=None):
    """Narrow lance shape — water lilies, lotus."""
    if w is None: w = h * 0.22
    return [
        (0, -h), (w*0.30, -h*0.60), (w, -h*0.12),
        (w*0.45, h*0.30), (0, h*0.38),
        (-w*0.45, h*0.30), (-w, -h*0.12), (-w*0.30, -h*0.60),
    ]

def petal_heart(h, w=None):
    """Heart/notched top — pansies, violas."""
    if w is None: w = h * 0.48
    return [
        (-w*0.15, -h*0.85), (w*0.15, -h*0.85),  # notch at top
        (w*0.50, -h*0.75), (w, -h*0.35),
        (w*0.80, h*0.10), (w*0.30, h*0.35),
        (0, h*0.42),
        (-w*0.30, h*0.35), (-w*0.80, h*0.10), (-w, -h*0.35), (-w*0.50, -h*0.75),
    ]

def petal_trumpet(h, w=None):
    """Funnel/trumpet shape — morning glory, datura, moonflower."""
    if w is None: w = h * 0.55
    return [
        (0, -h*0.15), (w, -h*0.30), (w*1.05, h*0.00),
        (w*0.80, h*0.40), (w*0.25, h*0.55),
        (0, h*0.58),
        (-w*0.25, h*0.55), (-w*0.80, h*0.40), (-w*1.05, h*0.00), (-w, -h*0.30),
    ]

def petal_frill(h, w=None):
    """Frilled/ruffled — carnations."""
    if w is None: w = h * 0.42
    pts = []
    n = 6
    for i in range(n):
        angle = -math.pi/2 + math.pi * i / (n-1)
        r = h * (0.58 + 0.08 * math.sin(i * 2.5))
        x = r * math.cos(angle) * (w / (h*0.58))
        y = r * math.sin(angle)
        pts.append((x, y))
    return pts


# ═══════════════════════════════════════════════════════════════
#  24 FLOWER DEFINITIONS
#  Each flower: { name_cn, name_en, colors: [petal, center, accent], petal_shape, petal_count, layers, center_style, size_mul }
# ═══════════════════════════════════════════════════════════════

FLOWERS = {
    0:  {"cn":"月见草",   "en":"Evening Primrose", "colors":["#FFFACD","#FFD54F","#FFE082"], "petal":"round",    "n":4,  "layers":1, "center":"dot",   "size":0.95},
    1:  {"cn":"夜来香",   "en":"Night Jasmine",    "colors":["#FAFAFA","#E8F5E9","#C8E6C9"], "petal":"pointed", "n":5,  "layers":1, "center":"star",  "size":0.85},
    2:  {"cn":"昙花",     "en":"Queen of Night",   "colors":["#FFFDE7","#FFF9C4","#FFE082"], "petal":"lance",   "n":8,  "layers":2, "center":"star",  "size":1.10},
    3:  {"cn":"月光花",   "en":"Moonflower",       "colors":["#F5F5F5","#E0E0E0","#BDBDBD"], "petal":"trumpet", "n":5,  "layers":1, "center":"dot",   "size":1.00},
    4:  {"cn":"牵牛花",   "en":"Morning Glory",    "colors":["#CE93D8","#AB47BC","#8E24AA"], "petal":"trumpet", "n":5,  "layers":1, "center":"star",  "size":1.05},
    5:  {"cn":"野蔷薇",   "en":"Wild Rose",        "colors":["#F8BBD0","#F48FB1","#EC407A"], "petal":"teardrop","n":5,  "layers":2, "center":"dot",   "size":0.95},
    6:  {"cn":"萱草",     "en":"Daylily",          "colors":["#FFCC80","#FF9800","#F57C00"], "petal":"pointed", "n":6,  "layers":1, "center":"star",  "size":1.00},
    7:  {"cn":"睡莲",     "en":"Water Lily",       "colors":["#FCE4EC","#F8BBD0","#E91E63"], "petal":"lance",   "n":8,  "layers":2, "center":"star",  "size":1.10},
    8:  {"cn":"蒲公英",   "en":"Dandelion",        "colors":["#FFF176","#FFEB3B","#FDD835"], "petal":"round",   "n":12, "layers":2, "center":"disk",  "size":1.15},
    9:  {"cn":"金盏花",   "en":"Marigold",         "colors":["#FFAB40","#FF6D00","#E65100"], "petal":"round",   "n":8,  "layers":2, "center":"disk",  "size":1.05},
    10: {"cn":"石竹花",   "en":"Dianthus",         "colors":["#F48FB1","#E91E63","#C2185B"], "petal":"frill",   "n":5,  "layers":1, "center":"dot",   "size":0.90},
    11: {"cn":"西番莲",   "en":"Passion Flower",   "colors":["#B39DDB","#7E57C2","#4527A0"], "petal":"pointed", "n":10, "layers":2, "center":"star",  "size":1.10},
    12: {"cn":"向日葵",   "en":"Sunflower",        "colors":["#FFD54F","#FFB300","#5D4037"], "petal":"round",   "n":12, "layers":2, "center":"disk",  "size":1.20},
    13: {"cn":"康乃馨",   "en":"Carnation",        "colors":["#EF9A9A","#E53935","#B71C1C"], "petal":"frill",   "n":5,  "layers":2, "center":"dot",   "size":0.95},
    14: {"cn":"雏菊",     "en":"Daisy",            "colors":["#FFFFFF","#E3F2FD","#FFD54F"], "petal":"round",   "n":12, "layers":1, "center":"disk",  "size":1.00},
    15: {"cn":"三色堇",   "en":"Pansy",            "colors":["#CE93D8","#FFD54F","#7B1FA2"], "petal":"heart",   "n":5,  "layers":1, "center":"dot",   "size":0.95},
    16: {"cn":"紫茉莉",   "en":"Four O'Clock",     "colors":["#E1BEE7","#9C27B0","#6A1B9A"], "petal":"trumpet", "n":5,  "layers":1, "center":"star",  "size":0.95},
    17: {"cn":"月见草",   "en":"Evening Primrose", "colors":["#FFF9C4","#FFEE58","#F9A825"], "petal":"round",    "n":4,  "layers":1, "center":"dot",   "size":0.95},
    18: {"cn":"曼陀罗",   "en":"Datura",           "colors":["#F3E5F5","#E1BEE7","#7B1FA2"], "petal":"trumpet", "n":5,  "layers":2, "center":"star",  "size":1.10},
    19: {"cn":"晚香玉",   "en":"Tuberose",         "colors":["#FAFAFA","#FFF8E1","#FFECB3"], "petal":"pointed", "n":6,  "layers":1, "center":"star",  "size":0.90},
    20: {"cn":"仙人掌花", "en":"Cactus Flower",    "colors":["#F8BBD0","#FF4081","#FFD54F"], "petal":"pointed", "n":8,  "layers":2, "center":"star",  "size":1.05},
    21: {"cn":"夜香紫罗兰","en":"Night Stock",     "colors":["#E8D5F5","#B39DDB","#7E57C2"], "petal":"round",   "n":4,  "layers":1, "center":"dot",   "size":0.85},
    22: {"cn":"栀子花",   "en":"Gardenia",         "colors":["#FAFAFA","#FFF8E1","#FFE082"], "petal":"teardrop","n":6,  "layers":2, "center":"dot",   "size":1.00},
    23: {"cn":"紫藤",     "en":"Wisteria",         "colors":["#D1C4E9","#9575CD","#512DA8"], "petal":"heart",   "n":6,  "layers":1, "center":"dot",   "size":0.90},
}

# Map petal type name → shape function
PETAL_FUNCS = {
    "teardrop": petal_teardrop,
    "round":    petal_round,
    "pointed":  petal_pointed,
    "lance":    petal_lance,
    "heart":    petal_heart,
    "trumpet":  petal_trumpet,
    "frill":    petal_frill,
}


# ═══════════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════

class FlowerClock:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🌸 Flower Clock")
        self.root.configure(bg=BG_CREAM)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.always_on_top = True

        # --- Sizing ---
        self.CLOCK_DIAM = 300
        self.PAD_X = 75
        self.PAD_TOP = 40
        self.PAD_BOTTOM = 80
        self.canvas_w = self.CLOCK_DIAM + self.PAD_X * 2
        self.canvas_h = self.CLOCK_DIAM + self.PAD_TOP + self.PAD_BOTTOM
        self.root.geometry(f"{self.canvas_w}x{self.canvas_h}+{self._center_geo()}")

        self.canvas = tk.Canvas(
            self.root, width=self.canvas_w, height=self.canvas_h,
            bg=BG_CREAM, highlightthickness=0,
        )
        self.canvas.pack()

        self.cx = self.canvas_w / 2
        self.cy = self.PAD_TOP + self.CLOCK_DIAM / 2
        self.face_r = self.CLOCK_DIAM / 2 - 6

        # --- State ---
        self._dx = self._dy = 0
        self._close_hover = False
        self._alarm_hover = False
        self._timer_hover = False

        # --- Alarm state ---
        self.alarms = []       # list of {hour, minute, enabled, repeat, label}
        self.alarm_triggered = set()  # set of alarm indices already fired this minute

        # --- Countdown state ---
        self._cd_start = None          # monotonic timestamp when active
        self.countdown_remaining = 0
        self.countdown_total = 0

        # --- Bind events ---
        self._bind()

        # --- Draw ---
        self._draw_all_static()
        self._draw_close_button("normal")
        self._draw_alarm_button("normal")
        self._draw_timer_button("normal")

        # --- Kick off ---
        self._tick()

    # ── Window helpers ────────────────────────────────────────
    def _center_geo(self) -> str:
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - self.canvas_w) // 2
        y = max(0, (sh - self.canvas_h) // 2 - 50)
        return f"{x}+{y}"

    # ── Event bindings ────────────────────────────────────────
    def _bind(self):
        c = self.canvas
        c.bind("<ButtonPress-1>",   self._on_press)
        c.bind("<B1-Motion>",       self._on_drag)
        c.bind("<Motion>",          self._on_motion)
        c.bind("<Button-3>",        self._menu)

        # Keyboard shortcuts (bind to root for focus independence)
        self.root.bind("<Escape>",          lambda e: self.root.destroy())
        self.root.bind("<Control-q>",       lambda e: self.root.destroy())
        self.root.bind("<Control-Q>",       lambda e: self.root.destroy())
        self.root.bind("<Control-t>",       lambda e: self._toggle_top())
        self.root.bind("<Control-T>",       lambda e: self._toggle_top())
        self.root.bind("<Control-a>",       lambda e: self._open_alarm_panel())
        self.root.bind("<Control-A>",       lambda e: self._open_alarm_panel())
        self.root.bind("<Control-Shift-T>", lambda e: self._open_countdown_panel())
        self.root.bind("<Control-Shift-t>", lambda e: self._open_countdown_panel())

    def _on_press(self, e):
        self._dx, self._dy = e.x, e.y
        idx = self._hit_idx(e.x, e.y)
        if idx == 0:  # close
            self.root.destroy()
        elif idx == 1:  # alarm
            self._open_alarm_panel()
        elif idx == 2:  # timer
            self._open_countdown_panel()

    def _on_drag(self, e):
        if self._hit_idx(self._dx, self._dy) >= 0:
            return
        x = self.root.winfo_x() + (e.x - self._dx)
        y = self.root.winfo_y() + (e.y - self._dy)
        self.root.geometry(f"+{x}+{y}")

    def _on_motion(self, e):
        idx = self._hit_idx(e.x, e.y)
        for i, attr in enumerate(["_close_hover", "_alarm_hover", "_timer_hover"]):
            was = getattr(self, attr)
            now = (i == idx)
            setattr(self, attr, now)
            if was != now:
                state = "hover" if now else "normal"
                if i == 0:
                    self._draw_close_button(state)
                elif i == 1:
                    self._draw_alarm_button(state)
                else:
                    self._draw_timer_button(state)

    def _menu(self, e):
        m = tk.Menu(self.root, tearoff=0, font=("Microsoft YaHei UI", 9))
        m.add_command(label="🔝 取消置顶" if self.always_on_top else "📌 窗口置顶", command=self._toggle_top)
        m.add_command(label="⏰ 闹钟设置", command=self._open_alarm_panel)
        m.add_command(label="⏱ 倒计时器", command=self._open_countdown_panel)
        m.add_separator()
        m.add_command(label="❌ 退出", command=self.root.destroy)
        m.tk_popup(e.x_root, e.y_root)

    def _toggle_top(self, event=None):
        self.always_on_top = not self.always_on_top
        self.root.attributes("-topmost", self.always_on_top)

    # ── Shared button geometry & helpers ────────────────────
    _BTN_X = property(lambda self: self.canvas_w - 28)
    _BTN_SPECS = [
        ("closebtn", 14, 16, 10, "close"),   # tag, by, hit_r, visual_r, kind
        ("alarmbtn",  46, 14, 9,  "alarm"),
        ("timerbtn",  78, 14, 9,  "timer"),
    ]

    def _btn_colors(self, state):
        """(fill, outline, text_fill) for normal/hover."""
        h = (state == "hover")
        return (BTN_HOVER if h else BTN_BG,
                "#C62828" if h else "#D7BBA8",
                "#FFFFFF" if h else "#8D6E63")

    def _hit_btn(self, x, y, by, hit_r):
        return (self._BTN_X - hit_r <= x <= self._BTN_X + hit_r and
                by - hit_r <= y <= by + hit_r)

    def _hit_idx(self, x, y):
        """Return index into _BTN_SPECS or -1."""
        for idx, (_, by, hit_r, _, _) in enumerate(self._BTN_SPECS):
            if self._hit_btn(x, y, by, hit_r):
                return idx
        return -1

    # ═══════════════════════════════════════════════════════════
    #  DRAWING: BUTTONS (close + icons)
    # ═══════════════════════════════════════════════════════════

    def _draw_close_button(self, state="normal"):
        self.canvas.delete("closebtn")
        bx, by, = self._BTN_X, 14
        fill, outline, tf = self._btn_colors(state)
        self.canvas.create_oval(bx-10, by-10, bx+10, by+10, fill=fill, outline=outline, width=1, tags="closebtn")
        self.canvas.create_line(bx-4, by-4, bx+4, by+4, fill=tf, width=2, capstyle=tk.ROUND, tags="closebtn")
        self.canvas.create_line(bx+4, by-4, bx-4, by+4, fill=tf, width=2, capstyle=tk.ROUND, tags="closebtn")

    def _draw_icon_button(self, tag, by, text, state="normal"):
        self.canvas.delete(tag)
        bx = self._BTN_X
        fill, outline, tf = self._btn_colors(state)
        self.canvas.create_oval(bx-9, by-9, bx+9, by+9, fill=fill, outline=outline, width=1, tags=tag)
        self.canvas.create_text(bx, by, text=text, font=("Segoe UI", 9), fill=tf, tags=tag)

    def _draw_alarm_button(self, state="normal"):
        self._draw_icon_button("alarmbtn", 46, "⏰", state)

    def _draw_timer_button(self, state="normal"):
        self._draw_icon_button("timerbtn", 78, "⏱", state)

    # ═══════════════════════════════════════════════════════════
    #  DRAWING: STATIC BACKGROUND
    # ═══════════════════════════════════════════════════════════

    def _draw_all_static(self):
        self.canvas.delete("static")
        self._draw_background_ring()
        self._draw_leaves()
        self._draw_petals(time.localtime())   # initial draw
        self._draw_clock_face()
        self._draw_hour_dots()

    def _draw_background_ring(self):
        r = self.face_r + 52
        self.canvas.create_oval(
            self.cx - r, self.cy - r,
            self.cx + r, self.cy + r,
            fill="#FDF5EC", outline="#F0E0D0", width=2, tags="static",
        )

    def _draw_leaves(self):
        """Small green leaves between petals."""
        for hour in range(12):
            angle = hour * 30 + 15
            leaf_r = self.face_r + 10
            lx, ly = rotate_pt(self.cx, self.cy, angle, leaf_r)
            lshape = [
                (0, -14), (4, -6), (3, 2), (0, 8), (-3, 2), (-4, -6)
            ]
            verts = rotate_verts(lshape, lx, ly, angle)
            self.canvas.create_polygon(verts, fill="#80B080", outline="#609860", width=1, smooth=True, tags="static")
            tip_x, tip_y = rotate_pt(lx, ly, angle, 10)
            self.canvas.create_line(lx, ly, tip_x, tip_y, fill="#609860", width=1, tags="static")

    def _get_hour_flower(self, hour_pos, is_pm):
        """Get the flower definition for a 12-hour clock position given AM/PM state.
        hour_pos: 0-11 (0=12 o'clock)."""
        if hour_pos == 0:
            h24 = 12 if is_pm else 0
        else:
            h24 = hour_pos + (12 if is_pm else 0)
        return FLOWERS.get(h24, FLOWERS[12])

    def _draw_petals(self, now):
        """Draw 12 flower decorations around the clock face."""
        self.canvas.delete("petals")
        is_pm = now.tm_hour >= 12
        current_hour_pos = now.tm_hour % 12
        if current_hour_pos == 0:
            current_hour_pos = 0  # 12 o'clock position

        for hour_pos in range(12):
            angle = hour_pos * 30
            flower = self._get_hour_flower(hour_pos, is_pm)
            is_current = (hour_pos == current_hour_pos)

            size_base = 48 * flower.get("size", 1.0)
            size = size_base * 1.18 if is_current else size_base
            petal_r = self.face_r + 6
            fcx, fcy = rotate_pt(self.cx, self.cy, angle, petal_r)

            # Glow ring for current hour flower
            if is_current:
                glow_r = size * 0.75
                self.canvas.create_oval(
                    fcx - glow_r, fcy - glow_r, fcx + glow_r, fcy + glow_r,
                    fill="", outline=GLOW_COLOR, width=3, tags="petals",
                )

            self._draw_flower_at(fcx, fcy, angle, size, flower, is_current, "petals")

    def _draw_flower_at(self, cx, cy, angle, size, flower_def, highlight=False, tags="flower"):
        """Draw a complete flower at (cx,cy), pointing outward at `angle`."""
        colors = flower_def["colors"]
        petal_fn = PETAL_FUNCS.get(flower_def["petal"], petal_teardrop)
        n_petals = flower_def["n"]
        layers = flower_def["layers"]
        center_type = flower_def["center"]

        step = 360.0 / n_petals
        for layer in range(layers):
            scale = 1.0 - layer * 0.22
            petal_verts = petal_fn(size * scale)
            fill_c = colors[0] if layer == 0 else lighten(colors[0], 1.15)
            outline_c = darken(fill_c, 0.75)
            # hoist: offset inner layer once, not inside the petal loop
            offset = step / 2 if (layers > 1 and layer == 1) else 0.0

            for i in range(n_petals):
                pa = angle + i * step + offset
                verts = rotate_verts(petal_verts, cx, cy, pa)
                self.canvas.create_polygon(
                    verts, fill=fill_c, outline=outline_c, width=1,
                    smooth=True, tags=tags,
                )

        # Center — single oval, size varies by type
        center_color = colors[-1] if len(colors) > 2 else colors[0]
        cr_map = {"disk": 0.30, "star": 0.18, "dot": 0.12}
        cr = size * cr_map.get(center_type, 0.12)
        w = 2 if center_type != "dot" else 1
        self.canvas.create_oval(
            cx - cr, cy - cr, cx + cr, cy + cr,
            fill=center_color, outline=darken(center_color), width=w, tags=tags,
        )
        # Disk detail dots (only for disk-type)
        if center_type == "disk":
            for i in range(5):
                da = i * 72
                dx, dy = rotate_pt(cx, cy, da, cr * 0.55)
                self.canvas.create_oval(dx-2, dy-2, dx+2, dy+2,
                                        fill=darken(center_color, 0.6), outline="", tags=tags)

    def _draw_clock_face(self):
        r = self.face_r
        self.canvas.create_oval(
            self.cx - r - 4, self.cy - r - 4,
            self.cx + r + 4, self.cy + r + 4,
            fill=RIM_OUTER, outline="", tags="static",
        )
        self.canvas.create_oval(
            self.cx - r, self.cy - r,
            self.cx + r, self.cy + r,
            fill=CLOCK_FACE, outline=RIM_INNER, width=2, tags="static",
        )

    def _draw_hour_dots(self):
        for hour in range(12):
            angle = hour * 30
            r = self.face_r - 16
            x, y = rotate_pt(self.cx, self.cy, angle, r)
            size = 6 if hour % 3 == 0 else 3
            fill = "#E57373" if hour % 3 == 0 else "#D0C0B0"
            self.canvas.create_oval(x-size, y-size, x+size, y+size, fill=fill, outline="", tags="static")

    # ═══════════════════════════════════════════════════════════
    #  DRAWING: CENTER FLOWER
    # ═══════════════════════════════════════════════════════════
    def _draw_center_flower(self, hour24):
        """Draw a flower at the clock centre representing the current hour."""
        self.canvas.delete("centerflower")
        flower = FLOWERS.get(hour24, FLOWERS[12])
        size = 24
        self._draw_flower_at(self.cx, self.cy, 0, size, flower, False, "centerflower")

    # ═══════════════════════════════════════════════════════════
    #  DRAWING: COUNTDOWN PROGRESS RING
    # ═══════════════════════════════════════════════════════════

    def _draw_countdown_ring(self, remaining, total):
        """Draw/update an arc ring around the clock face showing countdown progress."""
        self.canvas.delete("cdring")
        if total <= 0 or remaining <= 0:
            return
        frac = remaining / total
        r = self.face_r + 36
        extent = -frac * 359.99

        self.canvas.create_arc(
            self.cx - r, self.cy - r, self.cx + r, self.cy + r,
            start=90, extent=extent,
            style="arc", outline="#E57373", width=4,
            tags="cdring",
        )
        # Label
        mins = int(remaining // 60)
        secs = int(remaining % 60)
        label = f"{mins}:{secs:02d}"
        y_label = self.cy - r - 8
        self.canvas.create_text(
            self.cx, y_label,
            text=label, font=("Segoe UI", 10, "bold"),
            fill="#E57373", tags="cdring",
        )

    # ═══════════════════════════════════════════════════════════
    #  DRAWING: HANDS + DIGITAL
    # ═══════════════════════════════════════════════════════════

    def _draw_hands(self, h, m, s):
        self.canvas.delete("hands")
        ha = (h % 12) * 30 + m * 0.5
        self._one_hand(ha, self.face_r * 0.44, 8, HAND_HOUR)
        ma = m * 6 + s * 0.1
        self._one_hand(ma, self.face_r * 0.66, 5, HAND_MINUTE)
        sa = s * 6
        self._one_hand(sa, self.face_r * 0.78, 2, HAND_SECOND)
        # centre cap
        cr = 5
        self.canvas.create_oval(
            self.cx-cr, self.cy-cr, self.cx+cr, self.cy+cr,
            fill="#F48FB1", outline=darken("#F48FB1"), width=2, tags="hands",
        )

    def _one_hand(self, angle_deg, length, width, color):
        rad = math.radians(angle_deg - 90)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        tx, ty = self.cx + length * cos_a, self.cy + length * sin_a
        tail = length * 0.15
        bx, by = self.cx - tail * cos_a, self.cy - tail * sin_a
        self.canvas.create_line(bx, by, tx, ty, width=width, fill=color, capstyle=tk.ROUND, tags="hands")

    def _draw_digital(self, now):
        self.canvas.delete("digital")
        time_str = time.strftime("%H : %M : %S", now)
        wd_cn = ["星期一","星期二","星期三","星期四","星期五","星期六","星期日"]
        date_str = time.strftime("%Y年%m月%d日  ", now) + wd_cn[now.tm_wday]

        y_base = self.cy + self.face_r + 38
        self.canvas.create_text(self.cx, y_base, text=time_str, font=("Segoe UI", 18, "bold"), fill=TEXT_DARK, tags="digital")
        self.canvas.create_text(self.cx, y_base+22, text=date_str, font=("Microsoft YaHei UI", 9), fill=TEXT_LIGHT, tags="digital")

        # Current flower name
        flower = FLOWERS.get(now.tm_hour, FLOWERS[12])
        self.canvas.create_text(
            self.cx, y_base + 44,
            text=f"🌸 {flower['cn']} · {flower['en']}",
            font=("Microsoft YaHei UI", 9),
            fill=TEXT_LIGHT, tags="digital",
        )

    # ═══════════════════════════════════════════════════════════
    #  SHARED PANEL HELPER
    # ═══════════════════════════════════════════════════════════

    def _create_panel(self, title, width, height, attr):
        """Create a standardized Toplevel, or lift existing. Returns (win, frame) or (None, None)."""
        existing = getattr(self, attr, None)
        if existing and existing.winfo_exists():
            existing.lift()
            return None, None
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg="#FFF8F0")
        win.resizable(False, False)
        win.transient(self.root)
        wx = self.root.winfo_x() + 30
        wy = self.root.winfo_y() + self.root.winfo_height() + 10
        win.geometry(f"{width}x{height}+{wx}+{wy}")
        win.attributes("-topmost", True)
        f = tk.Frame(win, bg="#FFF8F0", padx=12, pady=12)
        f.pack(fill="both", expand=True)
        setattr(self, attr, win)
        return win, f

    # ═══════════════════════════════════════════════════════════
    #  ALARM PANEL
    # ═══════════════════════════════════════════════════════════

    def _open_alarm_panel(self):
        win, f = self._create_panel("⏰ 闹钟设置", 320, 240, '_alarm_win')
        if win is None:
            return

        tk.Label(f, text="⏰ 闹钟设置（最多 3 组）", font=("Microsoft YaHei UI", 11, "bold"),
                 bg="#FFF8F0", fg=TEXT_DARK).pack(anchor="w", pady=(0,8))

        list_frame = tk.Frame(f, bg="#FFF8F0")
        list_frame.pack(fill="both", expand=True)

        self._alarm_vars = []
        for i in range(3):
            row = tk.Frame(list_frame, bg="#FFF8F0")
            row.pack(fill="x", pady=2)
            existing = self.alarms[i] if i < len(self.alarms) else None
            var = {
                "enabled": tk.BooleanVar(value=existing["enabled"] if existing else False),
                "hour": tk.StringVar(value=str(existing["hour"]) if existing else "07"),
                "minute": tk.StringVar(value=str(existing["minute"]) if existing else "00"),
                "repeat": tk.BooleanVar(value=existing["repeat"] if existing else False),
                "label": tk.StringVar(value=existing["label"] if existing else ""),
            }
            self._alarm_vars.append(var)

            tk.Checkbutton(row, variable=var["enabled"], bg="#FFF8F0").pack(side="left")
            tk.Spinbox(row, from_=0, to=23, width=3, textvariable=var["hour"],
                       font=("Segoe UI", 10), justify="center").pack(side="left", padx=(0,2))
            tk.Label(row, text=":", font=("Segoe UI", 10, "bold"), bg="#FFF8F0").pack(side="left")
            tk.Spinbox(row, from_=0, to=59, width=3, textvariable=var["minute"],
                       font=("Segoe UI", 10), justify="center").pack(side="left", padx=(2,8))
            tk.Entry(row, textvariable=var["label"], width=12,
                     font=("Microsoft YaHei UI", 9)).pack(side="left", padx=(0,8))
            tk.Checkbutton(row, text="每天", variable=var["repeat"], bg="#FFF8F0",
                           font=("Microsoft YaHei UI", 8)).pack(side="left")

        btn_row = tk.Frame(f, bg="#FFF8F0")
        btn_row.pack(fill="x", pady=(10,0))
        tk.Button(btn_row, text="💾 保存", command=lambda: self._save_alarms(win),
                  bg="#F0D8C8", relief="flat", font=("Microsoft YaHei UI", 9),
                  cursor="hand2").pack(side="right", padx=4)
        tk.Button(btn_row, text="取消", command=lambda: self._close_panel('_alarm_win'),
                  bg="#E0E0E0", relief="flat", font=("Microsoft YaHei UI", 9),
                  cursor="hand2").pack(side="right", padx=4)

    def _close_panel(self, attr):
        """Destroy a panel and clear the reference."""
        win = getattr(self, attr, None)
        if win and win.winfo_exists():
            win.destroy()
        setattr(self, attr, None)

    def _save_alarms(self, win):
        """Persist alarm settings from the panel."""
        new_alarms = []
        for var in self._alarm_vars:
            if var["enabled"].get():
                new_alarms.append({
                    "enabled": True,
                    "hour": int(var["hour"].get()),
                    "minute": int(var["minute"].get()),
                    "repeat": var["repeat"].get(),
                    "label": var["label"].get(),
                })
        self.alarms = new_alarms
        self.alarm_triggered.clear()
        self._close_panel('_alarm_win')

    def _check_alarms(self, now):
        """Check if any alarm should fire this minute."""
        current = (now.tm_hour, now.tm_min)
        for i, alarm in enumerate(self.alarms):
            if not alarm.get("enabled", True):
                continue
            key = (i, now.tm_hour, now.tm_min, now.tm_mday if not alarm.get("repeat") else 0)
            if (alarm["hour"], alarm["minute"]) == current and key not in self.alarm_triggered:
                self.alarm_triggered.add(key)
                self._fire_alarm(alarm)
        # Clean old keys
        to_remove = set()
        for k in self.alarm_triggered:
            if k[1:] != current:
                to_remove.add(k)
        self.alarm_triggered -= to_remove

    def _fire_alarm(self, alarm):
        """Notify the user an alarm has triggered."""
        label = alarm.get("label", "") or "闹钟"
        # Flash window background
        self._flash_alarm(4)
        # System beep
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        # Popup
        messagebox.showinfo("⏰ 闹钟提醒", f"{label}\n\n现在时间：{alarm['hour']:02d}:{alarm['minute']:02d}",
                            parent=self.root)

    def _flash_alarm(self, count):
        if count <= 0:
            self.root.configure(bg=BG_CREAM)
            return
        self.root.configure(bg="#FFCDD2" if count % 2 == 0 else "#FFF9C4")
        self.root.after(300, lambda: self._flash_alarm(count-1))

    # ═══════════════════════════════════════════════════════════
    #  COUNTDOWN TIMER PANEL
    # ═══════════════════════════════════════════════════════════

    def _open_countdown_panel(self):
        win, f = self._create_panel("⏱ 倒计时器", 300, 200, '_cd_win')
        if win is None:
            return

        tk.Label(f, text="⏱ 倒计时器", font=("Microsoft YaHei UI", 11, "bold"),
                 bg="#FFF8F0", fg=TEXT_DARK).pack(anchor="w", pady=(0,8))

        preset_frame = tk.Frame(f, bg="#FFF8F0")
        preset_frame.pack(fill="x", pady=4)
        for p in (5, 10, 15, 25, 30, 45, 60):
            tk.Button(preset_frame, text=f"{p}分", width=4,
                      command=lambda v=p: self._start_countdown(v*60),
                      bg="#F0D8C8", relief="flat", font=("Microsoft YaHei UI", 8),
                      cursor="hand2").pack(side="left", padx=2)

        custom_frame = tk.Frame(f, bg="#FFF8F0")
        custom_frame.pack(fill="x", pady=8)
        tk.Label(custom_frame, text="自定义（分钟）:", font=("Microsoft YaHei UI", 9),
                 bg="#FFF8F0", fg=TEXT_DARK).pack(side="left")
        cd_var = tk.StringVar(value="1")
        tk.Spinbox(custom_frame, from_=1, to=180, width=5, textvariable=cd_var,
                   font=("Segoe UI", 10), justify="center").pack(side="left", padx=6)
        tk.Button(custom_frame, text="▶ 开始",
                  command=lambda: self._start_countdown(int(cd_var.get())*60),
                  bg="#E57373", fg="white", relief="flat", font=("Microsoft YaHei UI", 9),
                  cursor="hand2").pack(side="left", padx=4)

        tk.Button(f, text="⏹ 停止倒计时", command=self._stop_countdown,
                  bg="#E0E0E0", relief="flat", font=("Microsoft YaHei UI", 9),
                  cursor="hand2").pack(pady=(8,0))

    def _start_countdown(self, seconds):
        self._cd_start = time.monotonic()
        self.countdown_total = seconds
        self.countdown_remaining = seconds
        self._close_panel('_cd_win')

    def _stop_countdown(self):
        self._cd_start = None
        self.countdown_total = 0
        self.countdown_remaining = 0

    def _check_countdown(self):
        """Wall-clock based; returns True if countdown just finished."""
        if self._cd_start is not None:
            elapsed = time.monotonic() - self._cd_start
            remaining = self.countdown_total - elapsed
            if remaining <= 0:
                self._cd_start = None
                self.countdown_total = 0
                self.countdown_remaining = 0
                return True
            self.countdown_remaining = remaining
        return False

    # ═══════════════════════════════════════════════════════════
    #  MAIN TICK
    # ═══════════════════════════════════════════════════════════

    def _tick(self):
        now = time.localtime()
        h, m, s = now.tm_hour, now.tm_min, now.tm_sec
        ms = (time.perf_counter_ns() // 1_000_000) % 1000
        s_frac = s + ms / 1000.0

        self._draw_hands(h, m, s_frac)
        self._draw_digital(now)

        # Only draw countdown ring when active
        if self.countdown_remaining > 0:
            self._draw_countdown_ring(self.countdown_remaining, self.countdown_total)

        # Update petals + center flower on hour change
        if not hasattr(self, '_last_hour') or self._last_hour != h:
            self._last_hour = h
            self._draw_petals(now)
            self._draw_center_flower(h)

        # Check alarms on minute change
        if not hasattr(self, '_last_minute'):
            self._last_minute = -1
        if self._last_minute != m:
            self._last_minute = m
            self._check_alarms(now)

        # Check countdown
        if self._check_countdown():
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            self.root.configure(bg=BG_CREAM)
            messagebox.showinfo("⏱ 倒计时完成", "时间到！", parent=self.root)

        self.root.after(50, self._tick)

    def run(self):
        self.root.mainloop()


# ═══════════════════════════════════════════════════════════════
#  ENTRY
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    FlowerClock().run()
