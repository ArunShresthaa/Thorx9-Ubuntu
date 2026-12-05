"""Looks: the official software's skin images when available, otherwise a drawn look-alike.

The official software paints every screen from three full-window pictures
(normal / hover / pressed-or-checked) and overlays text.  thorx9 does the same
with the skin found on this computer; no artwork is shipped with thorx9.
"""

import math
import os

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Pango, PangoCairo  # noqa: E402

from ..skinfiles import find_skin_dir  # noqa: E402

PAGES = {
    "base": ("main_normal", "main_over", "main_down"),
    "advanced": ("advanced_normal", "advanced_over", "advanced_down"),
    "lighting": ("color_normal_gray", "color_over_yellow", "color_down_blue"),
}
PREVIEWS = {
    (255, 255, 0): "color_over_yellow", (0, 0, 255): "color_down_blue", (255, 0, 255): "color_pink",
    (0, 255, 0): "color_green", (255, 0, 0): "color_red", (0, 255, 255): "color_cyan",
    (255, 255, 255): "color_white", (0, 0, 0): "color_normal_gray",
}
STATES = {"normal": 0, "hover": 1, "active": 2}


class Skin:
    def __init__(self):
        self.pages, self.previews = {}, {}
        d = find_skin_dir()
        if not d:
            return
        try:
            load = lambda n: GdkPixbuf.Pixbuf.new_from_file(os.path.join(d, n + ".jpg"))
            self.pages = {p: [load(n) for n in names] for p, names in PAGES.items()}
            self.previews = {c: load(n) for c, n in PREVIEWS.items()}
        except GLib.Error:
            self.pages, self.previews = {}, {}

    @property
    def available(self):
        return bool(self.pages)

    def paint_page(self, cr, page):
        Gdk.cairo_set_source_pixbuf(cr, self.pages[page][0], 0, 0)
        cr.paint()

    def paint_state(self, cr, page, rect, state):
        paint_region(cr, self.pages[page][STATES[state]], rect)

    def paint_preview(self, cr, rect, rgb):
        best = min(self.previews, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, rgb)))
        paint_region(cr, self.previews[best], rect)


def paint_region(cr, pixbuf, rect):
    x, y, w, h = rect
    cr.save()
    cr.rectangle(x, y, w, h)
    cr.clip()
    Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
    cr.paint()
    cr.restore()


# ---------------------------------------------------------------------------
# drawing primitives (look-alike)

RED = (0.86, 0.04, 0.04)
WHITE = (1.0, 1.0, 1.0)


def rounded_rect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def gradient(cr, y0, y1, top, bottom):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    cr.set_source(g)


def label(cr, s, rect, color=WHITE, size=9, bold=False, align="center", family="Arial"):
    x, y, w, h = rect
    layout = PangoCairo.create_layout(cr)
    layout.set_font_description(Pango.FontDescription("%s %s %d" % (family, "Bold" if bold else "", size)))
    layout.set_text(str(s), -1)
    layout.set_width(int(w * Pango.SCALE))
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    layout.set_alignment({"center": Pango.Alignment.CENTER, "left": Pango.Alignment.LEFT,
                          "right": Pango.Alignment.RIGHT}[align])
    _, th = layout.get_pixel_size()
    cr.set_source_rgb(*color)
    cr.move_to(x, y + (h - th) / 2)
    PangoCairo.show_layout(cr, layout)


def ribbon(cr, rect):
    x, y, w, h = rect
    gradient(cr, y, y + h, (0.95, 0.15, 0.15), (0.55, 0.0, 0.0))
    rounded_rect(cr, x, y, w, h, 3)
    cr.fill()
    cr.move_to(x + w / 2 - 4, y + h)
    cr.line_to(x + w / 2, y + h + 4)
    cr.line_to(x + w / 2 + 4, y + h)
    cr.fill()


def push_button(cr, rect, state):
    x, y, w, h = rect
    if state == "normal":
        gradient(cr, y, y + h, (0.42, 0.42, 0.42), (0.16, 0.16, 0.16))
    else:
        gradient(cr, y, y + h, (0.95, 0.12, 0.12), (0.62, 0.0, 0.0))
    rounded_rect(cr, x, y, w, h, 2)
    cr.fill()


def tab(cr, rect, state):
    x, y, w, h = rect
    if state == "normal":
        gradient(cr, y, y + h, (0.42, 0.42, 0.42), (0.2, 0.2, 0.2))
    else:
        gradient(cr, y, y + h, (0.18, 0.18, 0.18), (0.08, 0.08, 0.08))
    cr.rectangle(x, y, w, h)
    cr.fill()


def checkbox(cr, rect, on, hover):
    x, y, w, h = rect
    s = min(w, h, 16)
    x, y = x + (w - s) / 2, y + (h - s) / 2
    cr.set_source_rgb(*(RED if on or hover else (0.25, 0.25, 0.25)))
    cr.rectangle(x, y, s, s)
    cr.fill()
    if on:
        cr.set_source_rgb(*WHITE)
        cr.set_line_width(2)
        cr.move_to(x + s * 0.22, y + s * 0.52)
        cr.line_to(x + s * 0.42, y + s * 0.72)
        cr.line_to(x + s * 0.78, y + s * 0.3)
        cr.stroke()


def radio(cr, rect, on, hover):
    x, y, w, h = rect
    r = min(w, h) / 2
    cx, cy = x + w / 2, y + h / 2
    gradient(cr, cy - r, cy + r, (0.35, 0.35, 0.35), (0.1, 0.1, 0.1))
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.fill()
    if on or hover:
        cr.set_source_rgb(*(RED if on else (0.6, 0.1, 0.1)))
        cr.arc(cx, cy, r * 0.55, 0, 2 * math.pi)
        cr.fill()


def dropdown(cr, rect, state):
    x, y, w, h = rect
    gradient(cr, y, y + h, (0.35, 0.35, 0.35), (0.18, 0.18, 0.18))
    cr.rectangle(x, y + 1, w, h - 2)
    cr.fill()
    cr.set_source_rgb(*(RED if state != "normal" else (0.9, 0.9, 0.9)))
    cr.move_to(x + w - 13, y + 10)
    cr.line_to(x + w - 5, y + 10)
    cr.line_to(x + w - 9, y + 15)
    cr.fill()


def window_button(cr, rect, kind, state):
    x, y, w, h = rect
    cr.set_source_rgb(*((0.2, 0.9, 0.2) if state != "normal" else WHITE))
    cr.set_line_width(2)
    cr.rectangle(x + 4, y + 4, w - 8, h - 8)
    cr.stroke()
    if kind == "minimize":
        cr.rectangle(x + 9, y + h / 2 - 2, w - 18, 4)
        cr.fill()
    else:
        cr.move_to(x + 10, y + 10)
        cr.line_to(x + w - 10, y + h - 10)
        cr.move_to(x + w - 10, y + 10)
        cr.line_to(x + 10, y + h - 10)
        cr.stroke()


def badge(cr, rect, number, highlighted):
    x, y, w, h = rect
    cr.set_source_rgb(*((0.35, 0.2, 0.85) if highlighted else RED))
    cr.arc(x + w / 2, y + h / 2, w / 2, 0, 2 * math.pi)
    cr.fill()
    label(cr, str(number), rect, WHITE, 8, True)


def slider_thumb(cr, rect):
    x, y, w, h = rect
    cx, cy = x + w / 2, y + h / 2
    g = cairo.RadialGradient(cx - 2, cy - 2, 1, cx, cy, 7)
    g.add_color_stop_rgb(0, 1, 1, 1)
    g.add_color_stop_rgb(1, 0.45, 0.45, 0.45)
    cr.set_source(g)
    cr.arc(cx, cy, 6.5, 0, 2 * math.pi)
    cr.fill()
    cr.set_source_rgb(0.25, 0.25, 0.25)
    cr.arc(cx, cy, 2.5, 0, 2 * math.pi)
    cr.fill()


def mouse_picture(cr, x, y, w, h, glow=RED):
    """A simple vector drawing of the mouse, used without the official skin."""
    cr.save()
    cr.translate(x, y)
    cr.scale(w / 160.0, h / 300.0)
    cr.move_to(80, 10)
    cr.curve_to(150, 10, 160, 90, 155, 170)
    cr.curve_to(150, 260, 120, 295, 80, 295)
    cr.curve_to(40, 295, 10, 260, 5, 170)
    cr.curve_to(0, 90, 10, 10, 80, 10)
    gradient(cr, 0, 300, (0.28, 0.28, 0.3), (0.08, 0.08, 0.09))
    cr.fill_preserve()
    cr.set_source_rgb(0.4, 0.4, 0.42)
    cr.set_line_width(1.5)
    cr.stroke()
    cr.move_to(80, 12)
    cr.line_to(80, 60)
    cr.stroke()
    cr.set_source_rgb(0.05, 0.05, 0.05)
    rounded_rect(cr, 71, 30, 18, 50, 8)
    cr.fill()
    cr.set_source_rgb(*glow)
    rounded_rect(cr, 76, 38, 8, 34, 4)
    cr.fill()
    cr.set_line_width(4)
    for sx, d in ((12, 1), (148, -1)):
        cr.move_to(sx, 140)
        cr.curve_to(sx + 4 * d, 190, sx + 8 * d, 230, sx + 18 * d, 260)
        cr.stroke()
    rounded_rect(cr, 66, 220, 28, 22, 4)
    cr.fill()
    cr.restore()


def chrome(cr, width):
    """Window background, header and tab bar of the look-alike."""
    cr.set_source_rgb(0, 0, 0)
    cr.paint()
    cr.set_source_rgb(*RED)
    cr.rectangle(0, 0, width, 10)
    cr.fill()
    label(cr, "FANTECH", (24, 28, 210, 34), WHITE, 22, True, "left", "Sans")
    label(cr, "THOR", (288, 28, 120, 40), RED, 26, True, "left", "Sans")
    label(cr, "X9", (414, 28, 60, 40), WHITE, 26, True, "left", "Sans")
    label(cr, "MACRO  RGB", (472, 28, 140, 18), WHITE, 11, False, "left", "Sans")
    label(cr, "GAMING MOUSE", (472, 48, 140, 18), WHITE, 11, False, "left", "Sans")
    label(cr, "日本語│", (643, 90, 58, 16), WHITE, 9, False, "left")
    label(cr, "English", (710, 90, 60, 16), WHITE, 9, False, "left")
    cr.set_source_rgb(0.1, 0.1, 0.1)
    cr.rectangle(44, 112, 416, 40)
    cr.fill()
