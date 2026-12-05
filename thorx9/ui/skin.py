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
# drawing helpers shared by both looks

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




def label(cr, s, rect, color=WHITE, size=9, bold=False, align="center", family=None):
    x, y, w, h = rect
    family = family or DEFAULT_FAMILY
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
    return layout.get_pixel_extents()[1].width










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
