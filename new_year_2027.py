#!/usr/bin/env python3
"""
2027 — Written in the Stars
A heartfelt, romantic, zero-dependency Python terminal show to welcome 2027.

Run instantly (with a dramatic 5-second countdown):
    python new_year_2027.py

Personalize from the command line:
    python new_year_2027.py --to "Ananya" --from "Harsh"

Sync with real midnight (2027-01-01 00:00:00):
    python new_year_2027.py --live --to "Ananya" --from "Harsh"
"""

from __future__ import annotations

import argparse
import ctypes
import math
import os
import random
import shutil
import sys
import textwrap
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

# ============================================================================
#  PERSONALIZE HERE (or pass --to "Name" --from "Your Name" on the CLI)
# ============================================================================

RECIPIENT_NAME = ""  # e.g. "Ananya" (leave blank for "My Favorite Person")
SENDER_NAME = ""     # e.g. "Harsh"  (leave blank for "Always yours")

TARGET_YEAR = 2027

# Heartfelt paragraphs revealed inside the glowing letter card in Act 4.
# Edit these freely to weave in your own favorite 2026 memories!
LETTER_PARAGRAPHS = [
    "Another 365 days are turning a page tonight, and out of every single moment "
    "2026 gave me, the brightest ones all have you in them.",

    "Thank you for the quiet laughs, the late-night conversations, and the effortless "
    "way you turn ordinary days into memories I never want to lose.",

    "As 2027 begins, I don't need grand resolutions — just more slow mornings, "
    "more unplanned adventures, and every new season side by side with you.",
]

# Short promises revealed below the letter.
PROMISES_FOR_2027 = [
    "Listen even closer to the little things that make you smile.",
    "Never let a busy day pass without reminding you how much you mean to me.",
    "Keep collecting quiet moments, crazy laughs, and starry nights with you.",
    "Choose you — today, tomorrow, and through every chapter of 2027.",
]

# Floating tags carried by sky lanterns when you press [L] in the finale.
LANTERN_TAGS = [
    "Always us",
    "More adventures",
    "Slow mornings",
    "Endless laughs",
    "Late-night talks",
    "Warm hugs",
    "You & me",
    "Starry nights",
    "2027 together",
    "My favorite person",
]

# ============================================================================
#  COLOR PALETTE & MATH HELPERS
# ============================================================================

RGB = Tuple[int, int, int]

SKY_TOP: RGB = (6, 8, 22)
SKY_MID: RGB = (14, 12, 34)
SKY_HORIZON: RGB = (28, 16, 44)

CARD_BG: RGB = (16, 13, 32)
CARD_BORDER: RGB = (232, 168, 184)
CARD_BORDER_GLOW: RGB = (255, 208, 148)

GOLD_BRIGHT: RGB = (255, 232, 156)
GOLD_WARM: RGB = (255, 196, 102)
ROSE_SOFT: RGB = (255, 168, 196)
ROSE_VIVID: RGB = (255, 94, 148)
CRIMSON_SOFT: RGB = (236, 68, 112)
LAVENDER: RGB = (196, 156, 255)
CREAM: RGB = (248, 240, 236)
MUTED_TEXT: RGB = (158, 146, 180)

FIREWORK_PALETTES: List[List[RGB]] = [
    [(255, 250, 220), (255, 214, 122), (255, 156, 82), (190, 80, 72)],   # Champagne Gold
    [(255, 235, 244), (255, 148, 190), (255, 82, 142), (175, 48, 106)],  # Rose Quartz
    [(242, 232, 255), (206, 162, 255), (156, 112, 245), (96, 68, 178)],  # Lavender Dream
    [(255, 244, 226), (255, 186, 152), (255, 118, 124), (186, 68, 92)],  # Sunset Peach
    [(232, 255, 252), (144, 238, 232), (92, 192, 232), (62, 114, 178)],  # Aurora Starlight
]

HEART_PALETTE: List[RGB] = [
    (255, 240, 246),
    (255, 158, 196),
    (255, 86, 144),
    (220, 48, 102),
]


def clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0.0, 1.0)


def lerp_color(c1: RGB, c2: RGB, t: float) -> RGB:
    t = clamp(t, 0.0, 1.0)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def sample_palette(palette: List[RGB], t: float) -> RGB:
    t = clamp(t, 0.0, 1.0)
    if len(palette) == 1:
        return palette[0]
    scaled = t * (len(palette) - 1)
    idx = int(scaled)
    if idx >= len(palette) - 1:
        return palette[-1]
    return lerp_color(palette[idx], palette[idx + 1], scaled - idx)


def ease_in_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3


def sky_color_at(y: int, height: int) -> RGB:
    t = y / max(1, height - 1)
    if t < 0.62:
        return lerp_color(SKY_TOP, SKY_MID, t / 0.62)
    return lerp_color(SKY_MID, SKY_HORIZON, (t - 0.62) / 0.38)


def heart_point(theta: float) -> Tuple[float, float]:
    """Parametric heart normalized roughly to [-1, 1], y pointing down."""
    hx = 16.0 * (math.sin(theta) ** 3)
    hy = -(
        13.0 * math.cos(theta)
        - 5.0 * math.cos(2.0 * theta)
        - 2.0 * math.cos(3.0 * theta)
        - math.cos(4.0 * theta)
    )
    return hx / 16.0, (hy - 2.0) / 15.0


# ============================================================================
#  BLOCK FONTS (STRICTLY SINGLE-WIDTH MONOSPACE UNICODE)
# ============================================================================

BIG_DIGITS = {
    "0": [
        " ████ ",
        "██  ██",
        "██  ██",
        "██  ██",
        "██  ██",
        "██  ██",
        " ████ ",
    ],
    "1": [
        "  ██  ",
        " ███  ",
        "  ██  ",
        "  ██  ",
        "  ██  ",
        "  ██  ",
        " ████ ",
    ],
    "2": [
        " ████ ",
        "██  ██",
        "    ██",
        "  ███ ",
        " ██   ",
        "██    ",
        "██████",
    ],
    "3": [
        " ████ ",
        "██  ██",
        "    ██",
        "  ███ ",
        "    ██",
        "██  ██",
        " ████ ",
    ],
    "4": [
        "██  ██",
        "██  ██",
        "██  ██",
        "██████",
        "    ██",
        "    ██",
        "    ██",
    ],
    "5": [
        "██████",
        "██    ",
        "█████ ",
        "    ██",
        "    ██",
        "██  ██",
        " ████ ",
    ],
    "6": [
        " ████ ",
        "██    ",
        "█████ ",
        "██  ██",
        "██  ██",
        "██  ██",
        " ████ ",
    ],
    "7": [
        "██████",
        "    ██",
        "   ██ ",
        "  ██  ",
        "  ██  ",
        "  ██  ",
        "  ██  ",
    ],
    "8": [
        " ████ ",
        "██  ██",
        "██  ██",
        " ████ ",
        "██  ██",
        "██  ██",
        " ████ ",
    ],
    "9": [
        " ████ ",
        "██  ██",
        "██  ██",
        " █████",
        "    ██",
        "██  ██",
        " ████ ",
    ],
    ":": [
        "   ",
        " █ ",
        "   ",
        "   ",
        "   ",
        " █ ",
        "   ",
    ],
    " ": [
        "  ",
        "  ",
        "  ",
        "  ",
        "  ",
        "  ",
        "  ",
    ],
}

BANNER_FONT = {
    "H": ["█  █", "█  █", "████", "█  █", "█  █"],
    "A": ["▄██▄", "█  █", "████", "█  █", "█  █"],
    "P": ["███▄", "█  █", "███▀", "█   ", "█   "],
    "Y": ["█   █", "▀█ █▀", "  █  ", "  █  ", "  █  "],
    "N": ["█   █", "██  █", "█ █ █", "█  ██", "█   █"],
    "E": ["████", "█   ", "███ ", "█   ", "████"],
    "W": ["█   █", "█   █", "█ █ █", "██ ██", "█   █"],
    "R": ["███▄", "█  █", "███▀", "█ █ ", "█  █"],
    " ": ["  ", "  ", "  ", "  ", "  "],
}


def render_glyph_text(text: str, font: dict, gap: int = 1) -> List[str]:
    glyphs = [font.get(ch, font[" "]) for ch in text]
    if not glyphs:
        return []
    rows = len(glyphs[0])
    spacer = " " * gap
    return [spacer.join(g[r] for g in glyphs) for r in range(rows)]


# ============================================================================
#  PLATFORM TERMINAL & NON-BLOCKING KEYBOARD INPUT
# ============================================================================


class TerminalController:
    """Handles Windows VT100/UTF-8 setup, alternate screen buffer, and non-blocking keys."""

    def __init__(self, interactive: bool = True) -> None:
        self.interactive = interactive
        self._orig_win_mode: Optional[int] = None
        self._orig_unix_termios = None
        self._active = False

    def __enter__(self) -> "TerminalController":
        if not self.interactive:
            return self
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

        if os.name == "nt":
            try:
                kernel32 = ctypes.windll.kernel32
                handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
                mode = ctypes.c_uint32()
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    self._orig_win_mode = mode.value
                    # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
                    kernel32.SetConsoleMode(handle, mode.value | 0x0004)
                kernel32.SetConsoleOutputCP(65001)
            except Exception:
                pass
        else:
            try:
                import termios
                import tty

                fd = sys.stdin.fileno()
                self._orig_unix_termios = termios.tcgetattr(fd)
                tty.setcbreak(fd)
            except Exception:
                self._orig_unix_termios = None

        # Alternate screen buffer, hide cursor, disable auto-wrap
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J\x1b[H")
        sys.stdout.flush()
        self._active = True
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if not self.interactive:
            return
        if self._active:
            sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
            sys.stdout.flush()
            self._active = False

        if os.name == "nt":
            if self._orig_win_mode is not None:
                try:
                    kernel32 = ctypes.windll.kernel32
                    handle = kernel32.GetStdHandle(-11)
                    kernel32.SetConsoleMode(handle, self._orig_win_mode)
                except Exception:
                    pass
        else:
            if self._orig_unix_termios is not None:
                try:
                    import termios

                    termios.tcsetattr(
                        sys.stdin.fileno(), termios.TCSADRAIN, self._orig_unix_termios
                    )
                except Exception:
                    pass

    def poll_keys(self) -> List[str]:
        """Return all pending keypresses without blocking."""
        if not self.interactive:
            return []
        keys: List[str] = []
        if os.name == "nt":
            import msvcrt

            while msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("\x00", "\xe0"):
                    # Consume extended scan code (arrows, function keys)
                    if msvcrt.kbhit():
                        msvcrt.getwch()
                    continue
                keys.append(ch)
        else:
            import select

            try:
                while select.select([sys.stdin], [], [], 0)[0]:
                    ch = sys.stdin.read(1)
                    if not ch:
                        break
                    keys.append(ch)
            except Exception:
                pass
        return keys


# ============================================================================
#  TRUECOLOR DOUBLE-BUFFERED CANVAS
# ============================================================================


class Canvas:
    """Fast 24-bit RGB character buffer that writes a full frame in one flush."""

    def __init__(self, width: int, height: int) -> None:
        self.width = max(40, width)
        self.height = max(18, height)
        self.row_sky: List[RGB] = [sky_color_at(y, self.height) for y in range(self.height)]
        self.chars: List[List[str]] = [[" "] * self.width for _ in range(self.height)]
        self.fg: List[List[RGB]] = [[CREAM] * self.width for _ in range(self.height)]
        self.bg: List[List[RGB]] = [[self.row_sky[y]] * self.width for y in range(self.height)]
        self.bold: List[List[bool]] = [[False] * self.width for _ in range(self.height)]

    def clear_sky(self) -> None:
        for y in range(self.height):
            sky = self.row_sky[y]
            self.chars[y] = [" "] * self.width
            self.fg[y] = [sky] * self.width
            self.bg[y] = [sky] * self.width
            self.bold[y] = [False] * self.width

    def put(
        self,
        x: int,
        y: int,
        ch: str,
        fg: RGB,
        bg: Optional[RGB] = None,
        bold: bool = False,
        alpha: float = 1.0,
    ) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            cell_bg = bg if bg is not None else self.bg[y][x]
            if bg is not None:
                self.bg[y][x] = bg
            if alpha < 0.999:
                fg = lerp_color(cell_bg, fg, alpha)
            self.chars[y][x] = ch
            self.fg[y][x] = fg
            self.bold[y][x] = bold

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        fg: RGB,
        bg: Optional[RGB] = None,
        bold: bool = False,
        alpha: float = 1.0,
    ) -> None:
        if y < 0 or y >= self.height or alpha <= 0.01:
            return
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                if ch == " " and bg is None:
                    if alpha > 0.35:
                        sky = self.row_sky[y]
                        self.chars[y][cx] = " "
                        self.fg[y][cx] = sky
                        self.bg[y][cx] = sky
                        self.bold[y][cx] = False
                    continue
                self.put(cx, y, ch, fg, bg=bg, bold=bold, alpha=alpha)

    def draw_centered(
        self,
        y: int,
        text: str,
        fg: RGB,
        bg: Optional[RGB] = None,
        bold: bool = False,
        alpha: float = 1.0,
    ) -> None:
        x = (self.width - len(text)) // 2
        self.draw_text(x, y, text, fg, bg=bg, bold=bold, alpha=alpha)

    def draw_gradient_lines(
        self,
        lines: List[str],
        top_y: int,
        palette: List[RGB],
        alpha: float = 1.0,
        shimmer_phase: float = 0.0,
        bold: bool = True,
    ) -> None:
        if not lines or alpha <= 0.01:
            return
        max_len = max(len(line) for line in lines)
        left_x = (self.width - max_len) // 2
        for r, line in enumerate(lines):
            y = top_y + r
            if y < 0 or y >= self.height:
                continue
            for c, ch in enumerate(line):
                if ch == " ":
                    continue
                x = left_x + c
                if 0 <= x < self.width:
                    grad_t = (c / max(1, max_len - 1)) * 0.65 + (r / max(1, len(lines) - 1)) * 0.35
                    wave = 0.12 * math.sin(shimmer_phase + c * 0.18 + r * 0.4)
                    color = sample_palette(palette, clamp(grad_t + wave, 0.0, 1.0))
                    self.put(x, y, ch, color, bold=bold, alpha=alpha)

    def fill_box(
        self,
        x0: int,
        y0: int,
        w: int,
        h: int,
        fill_bg: RGB,
        border_fg: RGB,
        border_alpha: float = 1.0,
        bg_alpha: float = 0.92,
    ) -> None:
        x1 = x0 + w - 1
        y1 = y0 + h - 1
        for y in range(max(0, y0), min(self.height, y1 + 1)):
            for x in range(max(0, x0), min(self.width, x1 + 1)):
                blended_bg = lerp_color(self.row_sky[y], fill_bg, bg_alpha)
                self.bg[y][x] = blended_bg
                self.chars[y][x] = " "
                self.fg[y][x] = blended_bg
                self.bold[y][x] = False

        if border_alpha <= 0.01:
            return
        # Rounded box corners & edges
        self.put(x0, y0, "╭", border_fg, alpha=border_alpha)
        self.put(x1, y0, "╮", border_fg, alpha=border_alpha)
        self.put(x0, y1, "╰", border_fg, alpha=border_alpha)
        self.put(x1, y1, "╯", border_fg, alpha=border_alpha)
        for x in range(x0 + 1, x1):
            t = abs((x - x0) / max(1, w - 1) - 0.5) * 2.0
            c = lerp_color(CARD_BORDER_GLOW, border_fg, t)
            self.put(x, y0, "─", c, alpha=border_alpha)
            self.put(x, y1, "─", c, alpha=border_alpha)
        for y in range(y0 + 1, y1):
            self.put(x0, y, "│", border_fg, alpha=border_alpha)
            self.put(x1, y, "│", border_fg, alpha=border_alpha)

    def render_ansi(self) -> str:
        """Compile the entire frame into a minimal-escape ANSI string."""
        out: List[str] = ["\x1b[H"]
        last_fg: Optional[RGB] = None
        last_bg: Optional[RGB] = None
        last_bold = False
        # Leave the final column empty on the last row to prevent terminal auto-scroll
        max_cols_last_row = self.width - 1

        for y in range(self.height):
            out.append(f"\x1b[{y + 1};1H")
            row_chars = self.chars[y]
            row_fg = self.fg[y]
            row_bg = self.bg[y]
            row_bold = self.bold[y]
            limit = max_cols_last_row if y == self.height - 1 else self.width
            for x in range(limit):
                ch = row_chars[x]
                fg = row_fg[x]
                bg = row_bg[x]
                b = row_bold[x]
                if bg != last_bg:
                    out.append(f"\x1b[48;2;{bg[0]};{bg[1]};{bg[2]}m")
                    last_bg = bg
                if ch != " ":
                    if b != last_bold:
                        out.append("\x1b[1m" if b else "\x1b[22m")
                        last_bold = b
                    if fg != last_fg:
                        out.append(f"\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m")
                        last_fg = fg
                out.append(ch)
        return "".join(out)


# ============================================================================
#  ANIMATION ENTITIES: STARS, SHOOTING STARS, FIREWORKS, LANTERNS, CONSTELLATION
# ============================================================================


@dataclass
class Star:
    nx: float  # normalized 0..1
    ny: float
    phase: float
    speed: float
    glyph: str
    tint: RGB


@dataclass
class ShootingStar:
    x: float
    y: float
    vx: float
    vy: float
    age: float = 0.0
    max_age: float = 0.85


@dataclass
class Spark:
    x: float
    y: float
    vx: float
    vy: float
    age: float
    max_age: float
    palette: List[RGB]
    gravity: float = 7.5
    drag: float = 0.965
    twinkle: bool = False
    heart_glyph: bool = False
    trail: List[Tuple[float, float]] = field(default_factory=list)


@dataclass
class Rocket:
    x: float
    y: float
    vx: float
    vy: float
    target_y: float
    kind: str  # "heart" | "chrysanthemum" | "double_ring" | "willow"
    palette: List[RGB]
    trail: List[Tuple[float, float]] = field(default_factory=list)


@dataclass
class SkyLantern:
    x: float
    y: float
    vy: float
    sway_phase: float
    sway_amp: float
    label: str = ""
    featured: bool = False
    age: float = 0.0


@dataclass
class ConstellationStar:
    sx: float
    sy: float
    tx: float
    ty: float
    delay: float
    glyph: str
    color: RGB
    ring_scale: float


class NightSkyEngine:
    """Manages persistent background stars, shooting stars, fireworks, and lanterns."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.rng = random.Random()
        self.stars: List[Star] = []
        self.shooting_stars: List[ShootingStar] = []
        self.rockets: List[Rocket] = []
        self.sparks: List[Spark] = []
        self.lanterns: List[SkyLantern] = []
        self._init_stars()

    def _init_stars(self) -> None:
        glyphs = ["·", "·", "·", ".", "°", "✦", "✧"]
        tints = [
            (210, 224, 255),
            (255, 240, 212),
            (255, 212, 232),
            (216, 204, 255),
        ]
        count = 85
        self.stars = [
            Star(
                nx=self.rng.random(),
                ny=self.rng.random() * 0.88,
                phase=self.rng.uniform(0.0, math.tau),
                speed=self.rng.uniform(0.9, 2.8),
                glyph=self.rng.choice(glyphs),
                tint=self.rng.choice(tints),
            )
            for _ in range(count)
        ]

    def resize(self, width: int, height: int) -> None:
        self.width = width
        self.height = height

    def launch_firework(
        self,
        kind: Optional[str] = None,
        x_ratio: Optional[float] = None,
        target_y_ratio: Optional[float] = None,
    ) -> None:
        if kind is None:
            kind = self.rng.choices(
                ["heart", "chrysanthemum", "double_ring", "willow"],
                weights=[0.38, 0.30, 0.18, 0.14],
                k=1,
            )[0]
        if x_ratio is None:
            x_ratio = self.rng.uniform(0.16, 0.84)
        if target_y_ratio is None:
            target_y_ratio = self.rng.uniform(0.18, 0.48)

        x = x_ratio * self.width
        target_y = target_y_ratio * self.height
        palette = HEART_PALETTE if kind == "heart" else self.rng.choice(FIREWORK_PALETTES)
        dist = max(4.0, (self.height - 2) - target_y)
        vy = -math.sqrt(2.0 * 14.0 * dist) - self.rng.uniform(2.0, 5.0)
        vx = self.rng.uniform(-4.0, 4.0)
        self.rockets.append(
            Rocket(
                x=x,
                y=float(self.height - 2),
                vx=vx,
                vy=vy,
                target_y=target_y,
                kind=kind,
                palette=palette,
            )
        )

    def spawn_burst_direct(self, x: float, y: float, kind: str, palette: List[RGB]) -> None:
        if kind == "heart":
            count = 54
            scale = min(self.width * 0.14, self.height * 0.34, 15.0)
            for i in range(count):
                theta = (i / count) * math.tau
                hx, hy = heart_point(theta)
                jitter = self.rng.uniform(0.92, 1.08)
                vx = hx * scale * 1.95 * jitter
                vy = hy * scale * 0.98 * jitter
                self.sparks.append(
                    Spark(
                        x=x,
                        y=y,
                        vx=vx,
                        vy=vy,
                        age=0.0,
                        max_age=self.rng.uniform(1.5, 2.3),
                        palette=palette,
                        gravity=4.2,
                        drag=0.945,
                        twinkle=True,
                        heart_glyph=(i % 7 == 0),
                    )
                )
            # Soft golden core shimmer
            for _ in range(16):
                ang = self.rng.uniform(0.0, math.tau)
                spd = self.rng.uniform(2.0, 7.5)
                self.sparks.append(
                    Spark(
                        x=x,
                        y=y,
                        vx=math.cos(ang) * spd * 1.9,
                        vy=math.sin(ang) * spd,
                        age=0.0,
                        max_age=self.rng.uniform(0.9, 1.4),
                        palette=FIREWORK_PALETTES[0],
                        gravity=3.0,
                        drag=0.94,
                        twinkle=True,
                    )
                )
        elif kind == "double_ring":
            pal2 = self.rng.choice(FIREWORK_PALETTES)
            for ring_idx, (n, spd, pal) in enumerate(
                [(36, 13.5, palette), (24, 7.5, pal2)]
            ):
                for i in range(n):
                    ang = (i / n) * math.tau + ring_idx * 0.12
                    s = spd * self.rng.uniform(0.92, 1.08)
                    self.sparks.append(
                        Spark(
                            x=x,
                            y=y,
                            vx=math.cos(ang) * s * 2.0,
                            vy=math.sin(ang) * s,
                            age=0.0,
                            max_age=self.rng.uniform(1.2, 1.9),
                            palette=pal,
                            gravity=6.2,
                            drag=0.955,
                            twinkle=(ring_idx == 1),
                        )
                    )
        elif kind == "willow":
            for _ in range(46):
                ang = self.rng.uniform(0.0, math.tau)
                spd = self.rng.uniform(4.0, 14.5)
                self.sparks.append(
                    Spark(
                        x=x,
                        y=y,
                        vx=math.cos(ang) * spd * 1.95,
                        vy=math.sin(ang) * spd * 0.92,
                        age=0.0,
                        max_age=self.rng.uniform(1.8, 2.7),
                        palette=FIREWORK_PALETTES[0],
                        gravity=9.5,
                        drag=0.96,
                        twinkle=True,
                    )
                )
        else:  # chrysanthemum
            for _ in range(48):
                ang = self.rng.uniform(0.0, math.tau)
                spd = self.rng.uniform(5.0, 15.0)
                self.sparks.append(
                    Spark(
                        x=x,
                        y=y,
                        vx=math.cos(ang) * spd * 2.0,
                        vy=math.sin(ang) * spd,
                        age=0.0,
                        max_age=self.rng.uniform(1.1, 1.9),
                        palette=palette,
                        gravity=6.8,
                        drag=0.952,
                        twinkle=self.rng.random() < 0.45,
                    )
                )

    def spawn_lantern(
        self,
        label: str = "",
        x_ratio: Optional[float] = None,
        featured: bool = False,
        avoid_center: bool = False,
    ) -> None:
        if x_ratio is None:
            if avoid_center and self.width >= 82:
                # Prefer graceful margins around a centered letter card
                x_ratio = (
                    self.rng.uniform(0.04, 0.14)
                    if self.rng.random() < 0.5
                    else self.rng.uniform(0.84, 0.94)
                )
            else:
                x_ratio = self.rng.uniform(0.10, 0.88)
        x = clamp(x_ratio * self.width, 3.0, self.width - 5.0)
        if featured and label:
            # Ensure room for the wish text next to the lantern
            x = clamp(self.width * 0.28 + self.rng.uniform(-6, 6), 4.0, max(5.0, self.width - len(label) - 10))
        self.lanterns.append(
            SkyLantern(
                x=x,
                y=float(self.height - 2),
                vy=self.rng.uniform(1.6, 2.5) if not featured else 2.2,
                sway_phase=self.rng.uniform(0.0, math.tau),
                sway_amp=self.rng.uniform(0.6, 1.4),
                label=label,
                featured=featured,
            )
        )

    def update(self, dt: float, allow_shooting_stars: bool = True) -> None:
        # Occasional shooting star
        if allow_shooting_stars and len(self.shooting_stars) < 2 and self.rng.random() < dt * 0.28:
            from_left = self.rng.random() < 0.5
            self.shooting_stars.append(
                ShootingStar(
                    x=self.rng.uniform(0.1, 0.45) * self.width if from_left else self.rng.uniform(0.55, 0.9) * self.width,
                    y=self.rng.uniform(0.04, 0.24) * self.height,
                    vx=self.rng.uniform(34.0, 48.0) * (1 if from_left else -1),
                    vy=self.rng.uniform(8.0, 14.0),
                    max_age=self.rng.uniform(0.55, 0.85),
                )
            )

        alive_ss: List[ShootingStar] = []
        for s in self.shooting_stars:
            s.x += s.vx * dt
            s.y += s.vy * dt
            s.age += dt
            if s.age < s.max_age and -4 <= s.x <= self.width + 4 and s.y < self.height:
                alive_ss.append(s)
        self.shooting_stars = alive_ss

        # Rockets
        alive_rockets: List[Rocket] = []
        for r in self.rockets:
            r.trail.append((r.x, r.y))
            if len(r.trail) > 6:
                r.trail.pop(0)
            r.x += r.vx * dt
            r.y += r.vy * dt
            r.vy += 14.0 * dt
            if r.y <= r.target_y or r.vy >= -1.5:
                self.spawn_burst_direct(r.x, r.y, r.kind, r.palette)
            else:
                alive_rockets.append(r)
        self.rockets = alive_rockets

        # Sparks
        alive_sparks: List[Spark] = []
        drag_pow = dt * 30.0
        for p in self.sparks:
            p.age += dt
            if p.age >= p.max_age:
                continue
            p.trail.append((p.x, p.y))
            if len(p.trail) > 3:
                p.trail.pop(0)
            factor = p.drag ** drag_pow
            p.vx *= factor
            p.vy = p.vy * factor + p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            if -2 <= p.x < self.width + 2 and -2 <= p.y < self.height + 2:
                alive_sparks.append(p)
        self.sparks = alive_sparks

        # Sky Lanterns
        alive_lanterns: List[SkyLantern] = []
        for lan in self.lanterns:
            lan.age += dt
            lan.y -= lan.vy * dt
            if lan.y > -4.0:
                alive_lanterns.append(lan)
        self.lanterns = alive_lanterns

    def draw_stars(self, canvas: Canvas, t: float) -> None:
        for st in self.stars:
            x = int(st.nx * (canvas.width - 1))
            y = int(st.ny * (canvas.height - 2))
            brightness = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * st.speed + st.phase))
            canvas.put(x, y, st.glyph, st.tint, alpha=brightness * 0.85)

        for ss in self.shooting_stars:
            fade = 1.0 - (ss.age / ss.max_age)
            steps = 7
            for i in range(steps):
                px = int(ss.x - ss.vx * 0.015 * i)
                py = int(ss.y - ss.vy * 0.015 * i)
                a = fade * (1.0 - i / steps)
                ch = "✦" if i == 0 else ("─" if abs(ss.vx) > abs(ss.vy) * 3 else "·")
                canvas.put(px, py, ch, GOLD_BRIGHT if i < 2 else (200, 218, 255), bold=(i == 0), alpha=a)

    def draw_lanterns(self, canvas: Canvas, t: float) -> None:
        for lan in self.lanterns:
            lx = int(lan.x + math.sin(t * 1.1 + lan.sway_phase) * lan.sway_amp)
            ly = int(lan.y)
            flicker = 0.88 + 0.12 * math.sin(t * 7.5 + lan.sway_phase)
            fade = clamp((lan.y + 3.0) / 5.0, 0.0, 1.0)
            a = fade * flicker

            outer = (255, 168, 86) if not lan.featured else (255, 198, 112)
            core = (255, 244, 196)
            rim = (218, 112, 68)

            # Subtle halo glow
            canvas.put(lx - 1, ly, "·", outer, alpha=a * 0.32)
            canvas.put(lx + 3, ly, "·", outer, alpha=a * 0.32)
            # 3x3 miniature lantern
            canvas.draw_text(lx, ly - 1, "▄▀▄", outer, alpha=a * 0.95)
            canvas.put(lx, ly, "▐", outer, alpha=a)
            canvas.put(lx + 1, ly, "▓", core, bold=True, alpha=a)
            canvas.put(lx + 2, ly, "▌", outer, alpha=a)
            canvas.draw_text(lx, ly + 1, "▀░▀", rim, alpha=a * 0.85)
            # Tiny trailing ember
            if int(t * 5 + lan.sway_phase) % 2 == 0:
                canvas.put(lx + 1, ly + 2, "·", GOLD_WARM, alpha=a * 0.5)

            if lan.label:
                tag_color = GOLD_BRIGHT if lan.featured else ROSE_SOFT
                tag_text = f" ✦ {lan.label}"
                canvas.draw_text(lx + 4, ly, tag_text, tag_color, bold=lan.featured, alpha=a * 0.92)

    def draw_fireworks(self, canvas: Canvas, t: float) -> None:
        # Rocket trails & heads
        for r in self.rockets:
            n = len(r.trail)
            for idx, (tx, ty) in enumerate(r.trail):
                a = (idx + 1) / max(1, n) * 0.65
                canvas.put(int(tx), int(ty), "·", GOLD_WARM, alpha=a)
            canvas.put(int(r.x), int(r.y), "✦", GOLD_BRIGHT, bold=True, alpha=1.0)

        # Sparks
        for p in self.sparks:
            life = p.age / p.max_age
            color = sample_palette(p.palette, life)
            fade = (1.0 - life) ** 1.15
            if p.twinkle and life > 0.45:
                if math.sin(t * 28.0 + p.x * 1.7 + p.y) < -0.25:
                    fade *= 0.25

            # Soft spark trail
            for i, (tx, ty) in enumerate(p.trail):
                ta = fade * ((i + 1) / (len(p.trail) + 1)) * 0.42
                canvas.put(int(tx), int(ty), "·", color, alpha=ta)

            if p.heart_glyph and life < 0.75:
                glyph = "♥"
            elif life < 0.25:
                glyph = "✦"
            elif life < 0.55:
                glyph = "*"
            elif life < 0.80:
                glyph = "•"
            else:
                glyph = "·"
            canvas.put(int(p.x), int(p.y), glyph, color, bold=(life < 0.35), alpha=fade)


# ============================================================================
#  MAIN SHOW ORCHESTRATOR (5 ACTS)
# ============================================================================


class NewYearShow:
    def __init__(
        self,
        recipient: str,
        sender: str,
        live_mode: bool = False,
        countdown_seconds: int = 5,
        fast: bool = False,
        interactive: bool = True,
        fixed_size: Optional[Tuple[int, int]] = None,
    ) -> None:
        self.recipient = recipient.strip()
        self.sender = sender.strip()
        self.live_mode = live_mode
        self.countdown_seconds = max(3, min(30, countdown_seconds))
        self.speed = 2.0 if fast else 1.0
        self.interactive = interactive
        self.fixed_size = fixed_size

        cols, rows = self._get_size()
        self.canvas = Canvas(cols, rows)
        self.sky = NightSkyEngine(cols, rows)

        self.target_dt = datetime(TARGET_YEAR, 1, 1, 0, 0, 0)
        self.wishes_saved_count = 0
        self.wishes_file = Path(__file__).resolve().parent / f"our_{TARGET_YEAR}_wishes.txt"

        # State machine
        self.act = "prelude"
        self.act_time = 0.0
        self.total_time = 0.0
        self.running = True
        self.constellation: List[ConstellationStar] = []
        self._letter_reveal_all = False
        self._letter_done = False

        # Finale interactive state
        self.lantern_tag_idx = 0
        self.wish_input_active = False
        self.wish_buffer = ""
        self.status_flash = ""
        self.status_flash_until = 0.0
        self._last_firework_at = 0.0
        self._last_lantern_at = 0.0
        self._banner_burst_done = False

    def _get_size(self) -> Tuple[int, int]:
        if self.fixed_size is not None:
            return self.fixed_size
        if not self.interactive:
            return (100, 32)
        size = shutil.get_terminal_size(fallback=(100, 32))
        return max(60, size.columns), max(20, size.lines)

    def _sync_resize(self) -> None:
        cols, rows = self._get_size()
        if cols != self.canvas.width or rows != self.canvas.height:
            self.canvas = Canvas(cols, rows)
            self.sky.resize(cols, rows)
            if self.act == "constellation":
                self._build_constellation()

    def _set_act(self, name: str) -> None:
        self.act = name
        self.act_time = 0.0
        if name == "celebration":
            self._banner_burst_done = False
            self._last_firework_at = -1.0
        elif name == "constellation":
            self._build_constellation()
        elif name == "letter":
            self._last_lantern_at = -1.0
            self._letter_reveal_all = False
            self._letter_done = False
            for _ in range(3):
                self.sky.spawn_lantern(avoid_center=True)
        elif name == "finale":
            self._last_firework_at = 0.0
            self._last_lantern_at = 0.0
            self.sky.launch_firework(kind="heart", x_ratio=0.25, target_y_ratio=0.26)
            self.sky.launch_firework(kind="heart", x_ratio=0.75, target_y_ratio=0.26)

    def _build_constellation(self) -> None:
        rng = random.Random(2027)
        cx = self.canvas.width / 2.0
        cy = self.canvas.height * 0.44
        radius_y = min(self.canvas.height * 0.27, self.canvas.width * 0.13, 9.5)
        radius_x = radius_y * 2.08

        stars: List[ConstellationStar] = []
        rings = [
            (1.00, 56, ["♥", "✦", "✧", "•"], ROSE_VIVID),
            (0.76, 38, ["✦", "·", "•"], ROSE_SOFT),
            (0.50, 22, ["·", "✧", "✦"], GOLD_BRIGHT),
        ]
        for scale, count, glyphs, base_col in rings:
            for i in range(count):
                theta = (i / count) * math.tau
                hx, hy = heart_point(theta)
                tx = cx + hx * radius_x * scale
                ty = cy + hy * radius_y * scale
                sx = rng.uniform(2.0, self.canvas.width - 3.0)
                sy = rng.uniform(1.0, self.canvas.height - 3.0)
                stars.append(
                    ConstellationStar(
                        sx=sx,
                        sy=sy,
                        tx=tx,
                        ty=ty,
                        delay=rng.uniform(0.0, 0.55),
                        glyph=glyphs[i % len(glyphs)],
                        color=base_col,
                        ring_scale=scale,
                    )
                )
        self.constellation = stars

    def _save_wish(self, wish_text: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        who = self.recipient if self.recipient else "Us"
        line = f"[{stamp}] (For {who}) {wish_text}\n"
        try:
            with self.wishes_file.open("a", encoding="utf-8") as fh:
                fh.write(line)
            self.wishes_saved_count += 1
        except Exception:
            pass

    def _handle_keys(self, keys: List[str]) -> None:
        for ch in keys:
            if self.wish_input_active:
                if ch == "\x1b":  # Esc cancels typing
                    self.wish_input_active = False
                    self.wish_buffer = ""
                elif ch in ("\r", "\n"):
                    text = self.wish_buffer.strip()
                    self.wish_input_active = False
                    self.wish_buffer = ""
                    if text:
                        self.sky.spawn_lantern(label=text, featured=True)
                        self.sky.launch_firework(kind="heart", x_ratio=0.72, target_y_ratio=0.25)
                        self._save_wish(text)
                        self.status_flash = (
                            f"✦ Your wish is floating into 2027 — saved to {self.wishes_file.name}"
                        )
                        self.status_flash_until = self.total_time + 5.0
                elif ch in ("\x08", "\x7f"):
                    self.wish_buffer = self.wish_buffer[:-1]
                elif ch.isprintable() and len(self.wish_buffer) < 46:
                    self.wish_buffer += ch
                continue

            low = ch.lower()
            if low == "q" or ch == "\x1b" or ch == "\x03":
                self.running = False
                return

            if self.act == "prelude" and ch in (" ", "\r", "\n"):
                self._set_act("countdown")
            elif self.act == "countdown" and self.live_mode and ch in (" ", "\r", "\n"):
                # Allow jumping from long live wait straight into the 5-second finale
                self.live_mode = False
                self.countdown_seconds = 5
                self.act_time = 0.0
            elif self.act == "letter" and ch in (" ", "\r", "\n"):
                if not self._letter_done and ch == " ":
                    self._letter_reveal_all = True
                else:
                    self._set_act("finale")
            elif self.act in ("celebration", "constellation") and ch in ("\r", "\n"):
                next_map = {
                    "celebration": "constellation",
                    "constellation": "letter",
                }
                self._set_act(next_map[self.act])
            elif self.act == "finale":
                if low == "f":
                    self.sky.launch_firework(kind="heart")
                    self.sky.launch_firework(kind=random.choice(["chrysanthemum", "double_ring"]))
                elif low == "l":
                    tag = LANTERN_TAGS[self.lantern_tag_idx % len(LANTERN_TAGS)]
                    self.lantern_tag_idx += 1
                    self.sky.spawn_lantern(label=tag)
                elif low == "w":
                    self.wish_input_active = True
                    self.wish_buffer = ""
                elif low == "r":
                    self.sky.rockets.clear()
                    self.sky.sparks.clear()
                    self.sky.lanterns.clear()
                    self._set_act("prelude")

    # ------------------------------------------------------------------
    #  ACT RENDERERS
    # ------------------------------------------------------------------

    def _render_prelude(self) -> None:
        duration = 6.2 / self.speed
        t = self.act_time * self.speed
        cy = self.canvas.height // 2

        line1 = f"Before {TARGET_YEAR - 1} quietly fades into memory..."
        line2 = (
            f"I built a small piece of the night sky just for you, {self.recipient}."
            if self.recipient
            else "I built a small piece of the night sky just for you."
        )

        # Gentle fade-in and fade-out
        a1 = clamp(t / 1.4, 0.0, 1.0) * clamp((6.0 - t) / 1.1, 0.0, 1.0)
        a2 = clamp((t - 2.0) / 1.5, 0.0, 1.0) * clamp((6.0 - t) / 1.1, 0.0, 1.0)

        self.canvas.draw_centered(cy - 2, "✦", GOLD_BRIGHT, bold=True, alpha=a1 * 0.9)
        self.canvas.draw_centered(cy, line1, CREAM, alpha=a1)
        self.canvas.draw_centered(cy + 2, line2, ROSE_SOFT, bold=True, alpha=a2)

        self.canvas.draw_centered(
            self.canvas.height - 2,
            "Sit back & watch  ·  [Space] Skip  ·  [Q] Quit",
            MUTED_TEXT,
            alpha=0.55,
        )

        if self.act_time >= duration:
            self._set_act("countdown")

    def _render_countdown(self) -> None:
        remaining: float
        waiting_live = False

        if self.live_mode:
            now = datetime.now()
            remaining = (self.target_dt - now).total_seconds()
            if remaining > 10.2:
                waiting_live = True
            elif remaining <= 0.0:
                self._set_act("celebration")
                return
        else:
            remaining = self.countdown_seconds - self.act_time
            if remaining <= 0.0:
                self._set_act("celebration")
                return

        cy = self.canvas.height // 2

        if waiting_live:
            # Serene live midnight countdown clock
            if self.total_time - self._last_lantern_at > 3.2:
                self.sky.spawn_lantern(avoid_center=False)
                self._last_lantern_at = self.total_time

            secs = max(0, int(math.ceil(remaining)))
            hh, rem = divmod(secs, 3600)
            mm, ss = divmod(rem, 60)
            clock_str = f"{hh:02d}:{mm:02d}:{ss:02d}"

            title = (
                f"✦  Counting down to {TARGET_YEAR} with you, {self.recipient}  ✦"
                if self.recipient
                else f"✦  Counting down to {TARGET_YEAR} with you  ✦"
            )
            self.canvas.draw_centered(cy - 6, title, ROSE_SOFT, bold=True, alpha=0.92)

            glyph_lines = render_glyph_text(clock_str, BIG_DIGITS, gap=1)
            self.canvas.draw_gradient_lines(
                glyph_lines,
                cy - 3,
                [GOLD_BRIGHT, ROSE_SOFT, LAVENDER],
                shimmer_phase=self.total_time * 1.8,
            )

            thoughts = [
                "Almost a brand-new year — and you're still my favorite part of every minute.",
                "Every second closer to midnight feels warmer knowing you're here.",
                "Stay right here... the sky is about to light up for you.",
            ]
            thought = thoughts[int(self.total_time // 7.5) % len(thoughts)]
            self.canvas.draw_centered(cy + 6, thought, CREAM, alpha=0.82)
            self.canvas.draw_centered(
                self.canvas.height - 2,
                "[Space] Preview midnight now  ·  [Q] Quit",
                MUTED_TEXT,
                alpha=0.65,
            )
        else:
            # Dramatic final countdown (10..1 or 5..1)
            num = max(1, int(math.ceil(remaining)))
            frac = remaining - math.floor(remaining)
            pulse = 0.78 + 0.22 * math.sin(frac * math.pi)

            # Soft glowing ring of sparkles around the digit
            ring_r = 6.0 + (1.0 - frac) * 5.0
            for i in range(16):
                ang = (i / 16.0) * math.tau + self.total_time * 1.4
                sx = int(self.canvas.width / 2 + math.cos(ang) * ring_r * 2.1)
                sy = int(cy + math.sin(ang) * ring_r * 0.85)
                col = GOLD_BRIGHT if i % 2 == 0 else ROSE_SOFT
                self.canvas.put(sx, sy, "✦" if i % 3 == 0 else "·", col, alpha=frac * 0.85)

            label = f"Welcoming {TARGET_YEAR} in..."
            self.canvas.draw_centered(cy - 6, label, ROSE_SOFT, alpha=0.9)

            glyph_lines = render_glyph_text(str(num), BIG_DIGITS, gap=2)
            self.canvas.draw_gradient_lines(
                glyph_lines,
                cy - 3,
                [GOLD_BRIGHT, ROSE_VIVID, LAVENDER],
                alpha=pulse,
                shimmer_phase=self.total_time * 4.0,
            )

            sub = "Make a wish..." if num <= 3 else "Almost midnight..."
            self.canvas.draw_centered(cy + 6, sub, GOLD_WARM, alpha=0.85)

    def _render_celebration(self) -> None:
        duration = 10.5 / self.speed
        t = self.act_time

        # Opening grand salvo right at midnight!
        if not self._banner_burst_done:
            self._banner_burst_done = True
            self.sky.launch_firework(kind="heart", x_ratio=0.50, target_y_ratio=0.28)
            self.sky.launch_firework(kind="chrysanthemum", x_ratio=0.22, target_y_ratio=0.25)
            self.sky.launch_firework(kind="double_ring", x_ratio=0.78, target_y_ratio=0.25)
            self.sky.launch_firework(kind="willow", x_ratio=0.35, target_y_ratio=0.35)
            self.sky.launch_firework(kind="heart", x_ratio=0.65, target_y_ratio=0.35)

        # Continuous celebration bursts
        if t < duration - 1.5 and t - self._last_firework_at > 0.65:
            self._last_firework_at = t
            self.sky.launch_firework()
            if random.random() < 0.45:
                self.sky.launch_firework(kind="heart")

        # Grand banner bloom
        fade_in = ease_out_cubic(clamp((t - 0.35) / 1.2, 0.0, 1.0))
        fade_out = clamp((duration - t) / 1.1, 0.0, 1.0)
        alpha = fade_in * fade_out

        if self.canvas.width >= 74:
            banner_lines = render_glyph_text("HAPPY NEW YEAR", BANNER_FONT, gap=1)
        else:
            banner_lines = (
                render_glyph_text("HAPPY", BANNER_FONT, gap=1)
                + [""]
                + render_glyph_text("NEW YEAR", BANNER_FONT, gap=1)
            )
        year_lines = render_glyph_text(str(TARGET_YEAR), BIG_DIGITS, gap=3)

        gap_y = 1 if self.canvas.height <= 26 else 2
        total_h = len(banner_lines) + gap_y + len(year_lines) + gap_y + 1
        top_y = max(1, (self.canvas.height - total_h) // 2)

        self.canvas.draw_gradient_lines(
            banner_lines,
            top_y,
            [GOLD_BRIGHT, ROSE_SOFT, ROSE_VIVID, LAVENDER],
            alpha=alpha,
            shimmer_phase=self.total_time * 3.0,
        )

        year_y = top_y + len(banner_lines) + gap_y
        self.canvas.draw_gradient_lines(
            year_lines,
            year_y,
            [GOLD_WARM, GOLD_BRIGHT, ROSE_SOFT],
            alpha=alpha,
            shimmer_phase=self.total_time * 2.4 + 1.2,
        )

        dedication = (
            f"✦  Happy New Year, {self.recipient} ♥  ✦"
            if self.recipient
            else "✦  Here's to a magical year together ♥  ✦"
        )
        self.canvas.draw_centered(year_y + len(year_lines) + gap_y, dedication, CREAM, bold=True, alpha=alpha)

        if t >= duration:
            self._set_act("constellation")

    def _render_constellation(self) -> None:
        duration = 8.4 / self.speed
        t = self.act_time * self.speed
        cx = self.canvas.width / 2.0
        cy = self.canvas.height * 0.44

        # Gentle heartbeat once stars converge
        formed = clamp((t - 2.6) / 0.8, 0.0, 1.0)
        beat = 1.0
        if formed > 0:
            cycle = (t * 1.25) % 1.0
            # Soft double-pulse heartbeat
            p1 = math.exp(-((cycle - 0.16) ** 2) / 0.004)
            p2 = 0.65 * math.exp(-((cycle - 0.34) ** 2) / 0.005)
            beat = 1.0 + 0.075 * formed * (p1 + p2)

        fade_out = clamp((8.4 - t) / 1.1, 0.0, 1.0)

        for cs in self.constellation:
            prog = ease_in_out_cubic(clamp((t - cs.delay) / 2.2, 0.0, 1.0))
            # Subtle swirl mid-flight
            swirl = math.sin(prog * math.pi) * 2.2
            x = lerp(cs.sx, cx + (cs.tx - cx) * beat, prog) + math.cos(cs.delay * 12 + t) * swirl
            y = lerp(cs.sy, cy + (cs.ty - cy) * beat, prog) + math.sin(cs.delay * 12 + t) * swirl * 0.45

            twinkle = 0.72 + 0.28 * math.sin(self.total_time * 4.5 + cs.delay * 20.0)
            col = lerp_color(cs.color, GOLD_BRIGHT, max(0.0, (beat - 1.0) * 8.0))
            self.canvas.put(int(x), int(y), cs.glyph, col, bold=(cs.ring_scale > 0.9), alpha=twinkle * fade_out)

        # Center glowing name / tribute inside the heart
        text_alpha = clamp((t - 2.4) / 1.1, 0.0, 1.0) * fade_out
        center_tag = f"♥ {self.recipient} ♥" if self.recipient else f"♥ {TARGET_YEAR} ♥"
        self.canvas.draw_centered(int(cy), center_tag, GOLD_BRIGHT, bold=True, alpha=text_alpha)

        caption_alpha = clamp((t - 3.3) / 1.2, 0.0, 1.0) * fade_out
        caption = f"Every star in my {TARGET_YEAR - 1} led me right back to you."
        self.canvas.draw_centered(
            min(self.canvas.height - 3, int(cy + min(self.canvas.height * 0.30, 11)) + 1),
            caption,
            CREAM,
            alpha=caption_alpha,
        )

        if self.act_time >= duration:
            self._set_act("letter")

    def _build_letter_lines(self, inner_width: int) -> List[Tuple[str, RGB, bool]]:
        """Assemble wrapped styled lines for the heartfelt letter card."""
        lines: List[Tuple[str, RGB, bool]] = []
        greeting = f"Dearest {self.recipient}," if self.recipient else "My favorite person,"
        lines.append((greeting, GOLD_BRIGHT, True))
        lines.append(("", CREAM, False))

        for para in LETTER_PARAGRAPHS:
            for wrapped in textwrap.wrap(para, width=inner_width):
                lines.append((wrapped, CREAM, False))
            lines.append(("", CREAM, False))

        lines.append((f"My little wishes for us in {TARGET_YEAR}:", ROSE_SOFT, True))
        for item in PROMISES_FOR_2027:
            wrapped = textwrap.wrap(item, width=max(20, inner_width - 3))
            for idx, wline in enumerate(wrapped):
                prefix = "✦ " if idx == 0 else "  "
                lines.append((prefix + wline, GOLD_WARM if idx == 0 else CREAM, False))

        lines.append(("", CREAM, False))
        signoff = (
            f"Always yours, {self.sender} ♥"
            if self.sender
            else f"Always yours — into {TARGET_YEAR} & beyond ♥"
        )
        lines.append((signoff, ROSE_VIVID, True))
        return lines

    def _render_letter(self) -> None:
        # Floating sky lanterns rising softly outside the card
        if self.total_time - self._last_lantern_at > 2.2:
            self._last_lantern_at = self.total_time
            self.sky.spawn_lantern(avoid_center=True)

        card_w = min(74, self.canvas.width - 4)
        inner_w = card_w - 6
        styled_lines = self._build_letter_lines(inner_w)

        pad_y = 1 if self.canvas.height <= 26 else 2
        max_visible = max(6, self.canvas.height - (pad_y * 2 + 4))
        if len(styled_lines) > max_visible:
            # Remove blank spacer lines first so short terminals show the entire note
            compact = [line for idx, line in enumerate(styled_lines) if line[0] != "" or idx == 1]
            if len(compact) <= max_visible:
                styled_lines = compact
            else:
                styled_lines = [line for line in styled_lines if line[0] != ""]

        # Typewriter progression across all characters
        chars_per_sec = 46.0 * self.speed
        total_chars = sum(len(text) + 6 for text, _, _ in styled_lines)
        budget = total_chars if self._letter_reveal_all else max(0, int((self.act_time - 0.5 / self.speed) * chars_per_sec))

        # Determine active typing line for smooth auto-scroll if note exceeds viewport
        active_line = 0
        acc = 0
        for idx, (text, _, _) in enumerate(styled_lines):
            acc += len(text) + 6
            active_line = idx
            if acc >= budget:
                break

        visible_count = min(len(styled_lines), max_visible)
        if len(styled_lines) > max_visible:
            scroll_start = max(0, min(len(styled_lines) - visible_count, active_line - visible_count + 2))
        else:
            scroll_start = 0

        card_h = visible_count + pad_y * 2
        x0 = (self.canvas.width - card_w) // 2
        y0 = max(1, (self.canvas.height - card_h) // 2)

        card_fade = ease_out_cubic(clamp(self.act_time * self.speed / 1.0, 0.0, 1.0))
        self.canvas.fill_box(
            x0, y0, card_w, card_h, CARD_BG, CARD_BORDER, border_alpha=card_fade, bg_alpha=0.90 * card_fade
        )

        header = (
            f" ✦ A {TARGET_YEAR} Note for {self.recipient} ✦ "
            if self.recipient
            else f" ✦ A {TARGET_YEAR} Note for You ✦ "
        )
        self.canvas.draw_centered(y0, header, GOLD_BRIGHT, bg=CARD_BG, bold=True, alpha=card_fade)

        consumed = 0
        cursor_drawn = False
        for idx, (text, col, bold) in enumerate(styled_lines):
            line_cost = len(text) + 6
            if consumed >= budget:
                break
            avail = budget - consumed
            if scroll_start <= idx < scroll_start + visible_count and text:
                ry = y0 + pad_y + (idx - scroll_start)
                shown = text[:avail]
                self.canvas.draw_text(x0 + 3, ry, shown, col, bg=CARD_BG, bold=bold, alpha=card_fade)
                if avail < len(text) and not cursor_drawn:
                    cursor_alpha = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(self.total_time * 9.0))
                    self.canvas.put(x0 + 3 + len(shown), ry, "▌", GOLD_BRIGHT, bg=CARD_BG, alpha=cursor_alpha)
                    cursor_drawn = True
            consumed += line_cost

        self._letter_done = budget >= total_chars
        if self._letter_done:
            prompt = f"Press [Enter] or [Space] to light up the {TARGET_YEAR} sky together ♥"
            if len(prompt) > card_w - 4:
                prompt = f"Press [Enter] to light up {TARGET_YEAR} together ♥"
            pulse = 0.65 + 0.35 * math.sin(self.total_time * 3.5)
            self.canvas.draw_centered(y0 + card_h - 1, f" {prompt} ", GOLD_BRIGHT, bg=CARD_BG, bold=True, alpha=pulse)
        else:
            self.canvas.draw_centered(
                self.canvas.height - 1,
                "[Space] Reveal letter  ·  [Enter] Finale  ·  [Q] Quit",
                MUTED_TEXT,
                alpha=0.55,
            )

    def _render_finale(self) -> None:
        # Gentle periodic ambient fireworks & sky lanterns
        if self.total_time - self._last_firework_at > 2.4:
            self._last_firework_at = self.total_time
            self.sky.launch_firework()
        if self.total_time - self._last_lantern_at > 4.2:
            self._last_lantern_at = self.total_time
            tag = LANTERN_TAGS[self.lantern_tag_idx % len(LANTERN_TAGS)]
            self.lantern_tag_idx += 1
            self.sky.spawn_lantern(label=tag)

        # Compact radiant greeting at the top
        title = (
            f"✦  Happy New Year {TARGET_YEAR}, {self.recipient} ♥  ✦"
            if self.recipient
            else f"✦  Happy New Year {TARGET_YEAR} ♥  ✦"
        )
        self.canvas.draw_centered(1, title, GOLD_BRIGHT, bold=True, alpha=0.95)
        sub = (
            f"With all my heart — {self.sender}"
            if self.sender
            else "Make a wish and release a lantern into our new year"
        )
        self.canvas.draw_centered(2, sub, ROSE_SOFT, alpha=0.82)

        # Wish input modal floating cleanly over the animated night sky
        if self.wish_input_active:
            box_w = min(64, self.canvas.width - 6)
            box_h = 7
            x0 = (self.canvas.width - box_w) // 2
            y0 = (self.canvas.height - box_h) // 2
            self.canvas.fill_box(x0, y0, box_w, box_h, CARD_BG, CARD_BORDER_GLOW, border_alpha=0.98, bg_alpha=0.94)
            self.canvas.draw_centered(
                y0, f" ✦ Release a {TARGET_YEAR} Wish Lantern ✦ ", GOLD_BRIGHT, bg=CARD_BG, bold=True
            )
            self.canvas.draw_text(
                x0 + 3, y0 + 2, "Type a wish & press [Enter] to send it to the stars:", ROSE_SOFT, bg=CARD_BG
            )
            cursor = "▌" if int(self.total_time * 3) % 2 == 0 else " "
            display_buf = self.wish_buffer[-(box_w - 10) :]
            self.canvas.draw_text(
                x0 + 3, y0 + 4, f"> {display_buf}{cursor}", CREAM, bg=CARD_BG, bold=True
            )
            self.canvas.draw_centered(
                y0 + box_h - 1, " [Enter] Launch   [Esc] Cancel ", MUTED_TEXT, bg=CARD_BG
            )

        # Status flash when a wish is saved
        if self.status_flash and self.total_time < self.status_flash_until:
            fade = clamp((self.status_flash_until - self.total_time) / 1.0, 0.0, 1.0)
            self.canvas.draw_centered(self.canvas.height - 3, self.status_flash, GOLD_BRIGHT, bold=True, alpha=fade)

        # Interactive control bar
        bar = "[F] Heart Firework   [L] Sky Lantern   [W] Write a Wish   [R] Replay   [Q] Quit"
        if len(bar) > self.canvas.width - 2:
            bar = "[F] Firework  [L] Lantern  [W] Wish  [R] Replay  [Q] Quit"
        self.canvas.draw_centered(self.canvas.height - 1, bar, ROSE_SOFT, alpha=0.88)

    # ------------------------------------------------------------------
    #  FRAME STEP & MAIN LOOP
    # ------------------------------------------------------------------

    def step(self, dt: float, keys: Optional[List[str]] = None) -> str:
        self._sync_resize()
        if keys:
            self._handle_keys(keys)
        if not self.running:
            return ""

        self.total_time += dt
        self.act_time += dt

        self.sky.update(dt)
        self.canvas.clear_sky()
        self.sky.draw_stars(self.canvas, self.total_time)
        self.sky.draw_lanterns(self.canvas, self.total_time)
        self.sky.draw_fireworks(self.canvas, self.total_time)

        if self.act == "prelude":
            self._render_prelude()
        elif self.act == "countdown":
            self._render_countdown()
        elif self.act == "celebration":
            self._render_celebration()
        elif self.act == "constellation":
            self._render_constellation()
        elif self.act == "letter":
            self._render_letter()
        elif self.act == "finale":
            self._render_finale()

        return self.canvas.render_ansi()

    def run(self) -> None:
        fps = 28.0
        frame_dt = 1.0 / fps
        with TerminalController(interactive=self.interactive) as term:
            last = time.perf_counter()
            while self.running:
                now = time.perf_counter()
                dt = min(0.08, max(0.005, now - last))
                last = now

                keys = term.poll_keys()
                frame = self.step(dt, keys)
                if not self.running:
                    break
                sys.stdout.write(frame)
                sys.stdout.flush()

                elapsed = time.perf_counter() - now
                sleep_for = frame_dt - elapsed
                if sleep_for > 0:
                    time.sleep(sleep_for)

        # Print a warm parting keepsake in the restored normal terminal
        self._print_farewell()

    def _print_farewell(self) -> None:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
        who = f", {self.recipient}" if self.recipient else ""
        print(f"\n  ✦ Happy New Year {TARGET_YEAR}{who} ♥ ✦")
        if self.wishes_saved_count > 0:
            print(f"  Your {TARGET_YEAR} wishes were saved to: {self.wishes_file}")
        print()


# ============================================================================
#  SELF-TEST (VERIFIES ALL 5 ACTS & CANVAS BOUNDS NON-INTERACTIVELY)
# ============================================================================


def run_self_test() -> int:
    sizes = [(68, 22), (80, 24), (110, 34)]
    for w, h in sizes:
        show = NewYearShow(
            recipient="Ananya",
            sender="Harsh",
            live_mode=False,
            countdown_seconds=3,
            fast=True,
            interactive=False,
            fixed_size=(w, h),
        )
        acts_visited = set()

        t0 = time.perf_counter()
        frames = 0
        for act_name in ["prelude", "countdown", "celebration", "constellation", "letter", "finale"]:
            show._set_act(act_name)
            for _ in range(18):
                frame = show.step(0.18)
                assert frame.startswith("\x1b[H"), "Missing ANSI cursor home"
                assert show.canvas.width == w and show.canvas.height == h
                acts_visited.add(show.act)
                frames += 1

        # Test live countdown rendering path as well
        live_show = NewYearShow(
            recipient="Ananya",
            sender="Harsh",
            live_mode=True,
            interactive=False,
            fixed_size=(w, h),
        )
        live_show._set_act("countdown")
        live_frame = live_show.step(0.1)
        assert live_frame.startswith("\x1b[H")

        # Test interactive finale triggers (firework, lantern, wish modal)
        show._set_act("finale")
        show.step(0.05, keys=["f", "l", "w"])
        assert show.wish_input_active is True
        show.step(0.05, keys=list("More starry nights together"))
        assert show.wish_buffer == "More starry nights together"
        # Cancel rather than writing a test wish file during self-test
        show.step(0.05, keys=["\x1b"])
        assert show.wish_input_active is False

        elapsed = (time.perf_counter() - t0) * 1000.0
        avg_ms = elapsed / max(1, frames)
        print(
            f"[OK] {w}x{h}: rendered {frames} frames across {sorted(acts_visited)} "
            f"in {elapsed:.1f}ms ({avg_ms:.2f}ms/frame)"
        )
    return 0


# ============================================================================
#  CLI ENTRYPOINT
# ============================================================================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=f"2027 — Written in the Stars: A romantic Python terminal show for {TARGET_YEAR}."
    )
    parser.add_argument(
        "--to",
        dest="recipient",
        default=RECIPIENT_NAME,
        help="Name of your special someone (e.g. --to 'Ananya').",
    )
    parser.add_argument(
        "--from",
        dest="sender",
        default=SENDER_NAME,
        help="Your name for the letter sign-off (e.g. --from 'Harsh').",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help=f"Sync the countdown to real local midnight ({TARGET_YEAR}-01-01 00:00:00).",
    )
    parser.add_argument(
        "--countdown",
        type=int,
        default=5,
        help="Countdown duration in seconds for instant mode (default: 5).",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Run prelude, letter typing, and transitions at 2x speed.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run non-interactive rendering & physics verification across all 5 acts.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.self_test:
        return run_self_test()

    show = NewYearShow(
        recipient=args.recipient,
        sender=args.sender,
        live_mode=args.live,
        countdown_seconds=args.countdown,
        fast=args.fast,
        interactive=True,
    )
    try:
        show.run()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
