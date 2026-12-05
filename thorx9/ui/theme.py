"""thorx9's own look, used when the official skin is not installed.

Original artwork drawn with cairo: dark graphite surfaces, card panels and one red accent.
Positions follow the official layout so the same hotspots work for both looks.
"""

import math
import os

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf  # noqa: E402

from . import skin as look  # noqa: E402

FONT = "Ubuntu, Noto Sans, Cantarell, DejaVu Sans, Sans"

BG_TOP = (0.055, 0.063, 0.078)
BG_BOTTOM = (0.020, 0.024, 0.031)
CARD = (0.071, 0.078, 0.098)
CARD_EDGE = (0.137, 0.149, 0.176)
FIELD = (0.086, 0.098, 0.118)
FIELD_EDGE = (0.200, 0.216, 0.251)
TEXT = (0.914, 0.922, 0.937)
MUTED = (0.545, 0.569, 0.612)
ACCENT = (0.890, 0.075, 0.165)
ACCENT_HI = (1.0, 0.25, 0.32)
ACCENT_LO = (0.66, 0.035, 0.11)

ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "thorx9.svg")
_icon_cache = {}

# card panels behind each tab's groups
CARDS = {
    "base": [(36, 162, 200, 322), (240, 190, 200, 216), (512, 136, 252, 386)],
    "advanced": [(44, 165, 340, 250), (398, 165, 225, 320), (627, 128, 137, 357)],
    "lighting": [(32, 185, 372, 300), (412, 185, 338, 285)],
}


def rgb(cr, color, alpha=1.0):
    cr.set_source_rgba(color[0], color[1], color[2], alpha)


def text(cr, s, rect, color=TEXT, size=9, bold=False, align="center"):
    """Draw s in the theme font; returns its width in pixels."""
    return look.label(cr, s, rect, color, size, bold, align, FONT)


def vgradient(cr, y0, y1, top, bottom):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    cr.set_source(g)


def box(cr, rect, radius, fill, edge=None, inset=0.5):
    x, y, w, h = rect
    look.rounded_rect(cr, x + inset, y + inset, w - 2 * inset, h - 2 * inset, radius)
    if callable(fill):
        fill()
    else:
        rgb(cr, fill)
    if edge is None:
        cr.fill()
        return
    cr.fill_preserve()
    rgb(cr, edge)
    cr.set_line_width(1)
    cr.stroke()


def glow(cr, path, color, width, layers=((14, 0.07), (9, 0.12), (5, 0.25))):
    """Soft light around a stroked path (cairo has no blur, so stack wide translucent strokes)."""
    cr.save()
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for extra, alpha in layers:
        path()
        rgb(cr, color, alpha)
        cr.set_line_width(width + extra)
        cr.stroke()
    path()
    rgb(cr, color)
    cr.set_line_width(width)
    cr.stroke()
    cr.restore()


def icon(cr, x, y, size):
    pb = _icon_cache.get(size)
    if pb is None:
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_size(ICON, size, size)
        except Exception:  # missing SVG loader: no emblem
            pb = False
        _icon_cache[size] = pb
    if pb:
        Gdk.cairo_set_source_pixbuf(cr, pb, x, y)
        cr.paint()


# ---------------------------------------------------------------------------
# window

def background(cr, width, height, page):
    vgradient(cr, 0, height, BG_TOP, BG_BOTTOM)
    cr.paint()
    # faint red light behind the emblem and in the lower right corner
    for cx, cy, r, a in ((60, 40, 260, 0.10), (width, height, 360, 0.06)):
        g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
        g.add_color_stop_rgba(0, ACCENT[0], ACCENT[1], ACCENT[2], a)
        g.add_color_stop_rgba(1, ACCENT[0], ACCENT[1], ACCENT[2], 0)
        cr.set_source(g)
        cr.paint()
    # fine diagonal grain
    cr.set_source_rgba(1, 1, 1, 0.012)
    cr.set_line_width(1)
    for d in range(-height, width, 7):
        cr.move_to(d, height)
        cr.line_to(d + height, 0)
    cr.stroke()
    # top accent line
    g = cairo.LinearGradient(0, 0, width, 0)
    g.add_color_stop_rgba(0, ACCENT[0], ACCENT[1], ACCENT[2], 1)
    g.add_color_stop_rgba(0.55, ACCENT[0], ACCENT[1], ACCENT[2], 0.35)
    g.add_color_stop_rgba(1, ACCENT[0], ACCENT[1], ACCENT[2], 0)
    cr.set_source(g)
    cr.rectangle(0, 0, width, 3)
    cr.fill()

    icon(cr, 24, 22, 56)
    x = 92 + text(cr, "THOR X9", (92, 26, 200, 28), TEXT, 20, True, "left")
    text(cr, "CONTROL", (x + 8, 26, 200, 28), ACCENT_HI, 20, False, "left")
    text(cr, "Settings for the Fantech X9 Thor gaming mouse", (93, 56, 360, 16), MUTED, 9, False, "left")
    # divider under the header
    cr.set_source_rgba(1, 1, 1, 0.06)
    cr.rectangle(24, 100, width - 48, 1)
    cr.fill()

    # tab bar container and the group cards of this page
    box(cr, (44, 112, 416, 40), 9, CARD, CARD_EDGE)
    for rect in CARDS.get(page, ()):
        card(cr, rect)


def card(cr, rect):
    x, y, w, h = rect
    look.rounded_rect(cr, x + 0.5, y + 0.5, w - 1, h - 1, 10)
    vgradient(cr, y, y + h, (0.082, 0.090, 0.112), CARD)
    cr.fill_preserve()
    rgb(cr, CARD_EDGE)
    cr.set_line_width(1)
    cr.stroke()
    # light catching the top edge
    g = cairo.LinearGradient(x, 0, x + w, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.5, 1, 1, 1, 0.08)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(g)
    cr.rectangle(x + 10, y + 0.5, w - 20, 1)
    cr.fill()


def section(cr, s, rect):
    """Heading of a group: small bold caption with a red accent bar under it."""
    x, y, w, h = rect
    text(cr, s.upper() if s.isascii() else s, rect, TEXT, 8, True)
    rgb(cr, ACCENT)
    look.rounded_rect(cr, x + w / 2 - 9, y + h, 18, 2, 1)
    cr.fill()


def language(cr, rect, label, state):
    x, y, w, h = rect
    if state == "active":
        box(cr, (x, y - 3, w, h + 6), 8, ACCENT)
    elif state == "hover":
        box(cr, (x, y - 3, w, h + 6), 8, FIELD, FIELD_EDGE)
    text(cr, label, rect, TEXT if state != "normal" else MUTED, 8, state == "active")


# ---------------------------------------------------------------------------
# controls

def push_button(cr, rect, state):
    x, y, w, h = rect
    if state == "active":
        box(cr, rect, 6, lambda: vgradient(cr, y, y + h, ACCENT_HI, ACCENT_LO))
        return
    top, bottom = ((0.19, 0.205, 0.235), (0.125, 0.137, 0.161)) if state == "hover" else \
        ((0.150, 0.162, 0.188), (0.098, 0.106, 0.125))
    box(cr, rect, 6, lambda: vgradient(cr, y, y + h, top, bottom), ACCENT if state == "hover" else FIELD_EDGE)


def tab(cr, rect, state):
    x, y, w, h = rect
    inner = (x + 4, y + 4, w - 8, h - 8)
    if state == "active":
        box(cr, inner, 7, lambda: vgradient(cr, y, y + h, (0.165, 0.176, 0.204), (0.118, 0.127, 0.149)), FIELD_EDGE)
        rgb(cr, ACCENT)
        look.rounded_rect(cr, x + w / 2 - 22, y + h - 7, 44, 3, 1.5)
        cr.fill()
    elif state == "hover":
        box(cr, inner, 7, (0.110, 0.120, 0.142))


def dropdown(cr, rect, state):
    x, y, w, h = rect
    box(cr, (x, y + 1, w, h - 2), 5, FIELD, ACCENT if state != "normal" else FIELD_EDGE)
    rgb(cr, ACCENT_HI if state != "normal" else MUTED)
    cr.set_line_width(1.6)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cx, cy = x + w - 11, y + h / 2
    cr.move_to(cx - 4, cy - 2)
    cr.line_to(cx, cy + 2)
    cr.line_to(cx + 4, cy - 2)
    cr.stroke()


def checkbox(cr, rect, on, hover):
    x, y, w, h = rect
    s = min(w, h, 16)
    r = (x + (w - s) / 2, y + (h - s) / 2, s, s)
    if on:
        box(cr, r, 4, lambda: vgradient(cr, r[1], r[1] + s, ACCENT_HI, ACCENT_LO))
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(r[0] + s * 0.25, r[1] + s * 0.52)
        cr.line_to(r[0] + s * 0.43, r[1] + s * 0.70)
        cr.line_to(r[0] + s * 0.76, r[1] + s * 0.32)
        cr.stroke()
    else:
        box(cr, r, 4, FIELD, ACCENT if hover else FIELD_EDGE)


def radio(cr, rect, on, hover):
    x, y, w, h = rect
    rad = min(w, h) / 2 - 0.5
    cx, cy = x + w / 2, y + h / 2
    cr.arc(cx, cy, rad, 0, 2 * math.pi)
    rgb(cr, FIELD)
    cr.fill_preserve()
    rgb(cr, ACCENT if on or hover else FIELD_EDGE)
    cr.set_line_width(1.5 if on else 1)
    cr.stroke()
    if on:
        cr.arc(cx, cy, rad * 0.5, 0, 2 * math.pi)
        rgb(cr, ACCENT_HI)
        cr.fill()


def window_button(cr, rect, kind, state):
    x, y, w, h = rect
    if state != "normal":
        box(cr, (x + 3, y + 3, w - 6, h - 6), 7, ACCENT if kind == "close" else (0.16, 0.17, 0.2))
    rgb(cr, TEXT if state != "normal" else MUTED)
    cr.set_line_width(1.8)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cx, cy = x + w / 2, y + h / 2
    if kind == "minimize":
        cr.move_to(cx - 6, cy)
        cr.line_to(cx + 6, cy)
    else:
        cr.move_to(cx - 5, cy - 5)
        cr.line_to(cx + 5, cy + 5)
        cr.move_to(cx + 5, cy - 5)
        cr.line_to(cx - 5, cy + 5)
    cr.stroke()


def badge(cr, rect, number, highlighted):
    x, y, w, h = rect
    cx, cy, r = x + w / 2, y + h / 2, w / 2
    if highlighted:
        cr.arc(cx, cy, r + 4, 0, 2 * math.pi)
        rgb(cr, ACCENT, 0.35)
        cr.fill()
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    rgb(cr, TEXT if highlighted else ACCENT)
    cr.fill_preserve()
    cr.set_source_rgba(0, 0, 0, 0.35)
    cr.set_line_width(1)
    cr.stroke()
    text(cr, str(number), rect, ACCENT if highlighted else (1, 1, 1), 8, True)


def field(cr, rect, edge=FIELD_EDGE):
    box(cr, rect, 4, FIELD, edge)


def track(cr, x0, x1, y, fraction):
    """Slider rail with the part up to the value lit."""
    box(cr, (x0, y - 3, x1 - x0, 6), 3, (0.04, 0.045, 0.055), FIELD_EDGE)
    if fraction > 0:
        lit = max(6, (x1 - x0) * fraction)
        box(cr, (x0, y - 3, lit, 6), 3, lambda: _hgrad(cr, x0, x0 + lit))


def _hgrad(cr, x0, x1):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgb(0, *ACCENT_LO)
    g.add_color_stop_rgb(1, *ACCENT_HI)
    cr.set_source(g)


def thumb(cr, cx, cy):
    cr.arc(cx, cy + 1, 8, 0, 2 * math.pi)
    cr.set_source_rgba(0, 0, 0, 0.45)
    cr.fill()
    cr.arc(cx, cy, 7.5, 0, 2 * math.pi)
    vgradient(cr, cy - 7, cy + 7, (1, 1, 1), (0.78, 0.80, 0.84))
    cr.fill_preserve()
    rgb(cr, ACCENT)
    cr.set_line_width(2)
    cr.stroke()


def stepper(cr, rect, up, hover=False):
    x, y, w, h = rect
    box(cr, rect, 4, FIELD, ACCENT if hover else FIELD_EDGE)
    rgb(cr, TEXT if hover else MUTED)
    cr.set_line_width(1.6)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cx, cy = x + w / 2, y + h / 2
    d = -1 if up else 1
    cr.move_to(cx - 4, cy - 2 * d)
    cr.line_to(cx, cy + 2 * d)
    cr.line_to(cx + 4, cy - 2 * d)
    cr.stroke()


# ---------------------------------------------------------------------------
# the mouse

def mouse(cr, x, y, w, h, light=ACCENT):
    """Top view of the X9 Thor, original vector art. Same outline proportions as the
    official picture so the button badges line up."""
    cr.save()
    cr.translate(x, y)
    cr.scale(w / 160.0, h / 300.0)
    lit = any(c > 0.2 for c in light)

    def body():
        cr.move_to(80, 10)
        cr.curve_to(150, 10, 160, 90, 155, 170)
        cr.curve_to(150, 260, 120, 295, 80, 295)
        cr.curve_to(40, 295, 10, 260, 5, 170)
        cr.curve_to(0, 90, 10, 10, 80, 10)
        cr.close_path()

    # shadow on the desk
    g = cairo.RadialGradient(80, 290, 10, 80, 290, 95)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(g)
    cr.save()
    cr.scale(1, 0.25)
    cr.arc(80, 290 / 0.25, 95, 0, 2 * math.pi)
    cr.restore()
    cr.fill()

    def strip(sx, d):
        return lambda: (cr.move_to(sx, 128), cr.curve_to(sx + 2 * d, 185, sx + 8 * d, 232, sx + 22 * d, 266))

    if lit:  # light leaking around the side strips, under the shell
        for sx, d in ((10, 1), (150, -1)):
            glow(cr, strip(sx, d), light, 4, ((22, 0.05), (14, 0.09), (8, 0.18)))

    body()
    g = cairo.LinearGradient(0, 0, 160, 300)
    g.add_color_stop_rgb(0, 0.32, 0.34, 0.39)
    g.add_color_stop_rgb(0.4, 0.15, 0.16, 0.19)
    g.add_color_stop_rgb(1, 0.05, 0.055, 0.065)
    cr.set_source(g)
    cr.fill_preserve()
    cr.set_source_rgba(1, 1, 1, 0.18)
    cr.set_line_width(1.5)
    cr.stroke()

    # gloss on the left button
    cr.move_to(30, 50)
    cr.curve_to(40, 26, 60, 18, 74, 17)
    cr.set_source_rgba(1, 1, 1, 0.22)
    cr.set_line_width(3)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.stroke()

    # button split and the seam where the buttons end
    cr.set_source_rgba(0, 0, 0, 0.75)
    cr.set_line_width(2)
    cr.move_to(80, 12)
    cr.line_to(80, 98)
    cr.stroke()
    cr.move_to(10, 104)
    cr.curve_to(40, 116, 120, 116, 150, 104)
    cr.set_source_rgba(0, 0, 0, 0.55)
    cr.stroke()

    # the two buttons behind the wheel, marked + (front, button 6) and - (rear, button 7)
    for cy, plus in ((125, True), (152, False)):
        look.rounded_rect(cr, 70, cy - 9, 20, 18, 5)
        cr.set_source_rgb(0.07, 0.075, 0.09)
        cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.set_line_width(1)
        cr.stroke()
        cr.set_source_rgba(1, 1, 1, 0.55)
        cr.set_line_width(1.8)
        cr.move_to(75, cy)
        cr.line_to(85, cy)
        if plus:
            cr.move_to(80, cy - 5)
            cr.line_to(80, cy + 5)
        cr.stroke()

    # scroll wheel
    look.rounded_rect(cr, 69, 26, 22, 58, 10)
    cr.set_source_rgb(0.02, 0.02, 0.025)
    cr.fill()
    wheel = light if lit else (0.25, 0.26, 0.3)
    if lit:
        glow(cr, lambda: (cr.move_to(80, 38), cr.line_to(80, 72)), wheel, 9, ((10, 0.10), (5, 0.2)))
    look.rounded_rect(cr, 75, 33, 10, 44, 5)
    cr.set_source_rgb(*wheel)
    cr.fill()
    cr.set_source_rgba(0, 0, 0, 0.35)
    cr.set_line_width(1.2)
    for ry in range(38, 74, 6):
        cr.move_to(76, ry)
        cr.line_to(84, ry)
    cr.stroke()

    # side strips
    for sx, d in ((10, 1), (150, -1)):
        strip(sx, d)()
        cr.set_source_rgb(*(light if lit else (0.2, 0.2, 0.23)))
        cr.set_line_width(3.5)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.stroke()

    # palm emblem: a small lit chevron
    if lit:
        glow(cr, lambda: (cr.move_to(68, 222), cr.line_to(80, 234), cr.line_to(92, 222)), light, 4,
             ((10, 0.08), (5, 0.18)))
    else:
        cr.move_to(68, 222)
        cr.line_to(80, 234)
        cr.line_to(92, 222)
        cr.set_source_rgb(0.25, 0.26, 0.3)
        cr.set_line_width(4)
        cr.stroke()
    cr.restore()
