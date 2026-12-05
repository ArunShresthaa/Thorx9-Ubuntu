"""LED Setting: lighting mode, cycle speed, cycle colours, live preview."""

import math

from .. import model  # noqa: F401
from ..model import CYCLE_COLORS, LED_MODES
from . import skin as look
from .canvas import Page
from .strings import tr

PREVIEW = (35, 221, 380, 255)
CYCLE = [(x, 303, 20, 18) for x in (422, 446, 471, 495, 520, 545, 569)]
MODE_BOX = [(431, 377 + 20 * i, 16, 16) for i in range(4)]
MODE_TEXT = [(454, 375 + 20 * i, 66, 20) for i in range(4)]
SPEED = [(532, 376, 18, 18), (592, 376, 18, 18), (652, 376, 18, 18),
         (532, 396, 18, 18), (592, 396, 18, 18), (652, 396, 18, 18)]


class LightingPage(Page):
    name = "lighting"

    def __init__(self, app):
        super().__init__(app)
        for i, r in enumerate(CYCLE):
            self.add(r, "hidden", lambda i=i: self.toggle_color(i), tag=("cycle", i))
        for i, mode in enumerate(LED_MODES):
            self.add(MODE_BOX[i], "check", lambda m=mode: self.set_mode(m), lambda m=mode: self.lighting.mode == m)
            self.add(MODE_TEXT[i], "hidden", lambda m=mode: self.set_mode(m))
        for i, r in enumerate(SPEED):
            self.add(r, "radio", lambda s=i + 1: self.set_speed(s), lambda s=i + 1: self.lighting.seconds == s)

    @property
    def lighting(self):
        return self.profile.lighting

    def toggle_color(self, i):
        self.lighting.cycle_mask ^= 1 << i
        self.changed()

    def set_mode(self, mode):
        self.lighting.mode = mode
        self.changed()

    def set_speed(self, seconds):
        self.lighting.seconds = seconds
        self.changed()

    def preview_color(self, t):
        """Colour and brightness of the mouse LEDs at time t (seconds)."""
        lt = self.lighting
        own = tuple(self.profile.dpi[self.profile.effective_active_dpi()].color)
        if lt.mode == "off":
            return (0, 0, 0), 1.0
        if lt.mode == "cyclic":
            colors = [c for i, c in enumerate(CYCLE_COLORS) if lt.cycle_mask & (1 << i)] or [(0, 0, 0)]
            return colors[int(t / lt.seconds) % len(colors)], 1.0
        if lt.mode == "fixed":   # breathing in the active DPI colour
            return own, 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * t / lt.seconds))
        return own, 1.0

    def draw_lookalike(self, cr):
        for r in ((138, 195, 124, 19), (421, 195, 100, 20), (421, 275, 124, 20), (420, 349, 124, 20)):
            look.ribbon(cr, r)
        cr.set_source_rgb(0.4, 0.4, 0.4)
        cr.set_line_width(1)
        cr.rectangle(427.5, 374.5, 280, 81)
        cr.move_to(519.5, 374.5)
        cr.line_to(519.5, 455.5)
        cr.stroke()

    def draw(self, cr, skinned):
        lang = self.lang
        look.label(cr, tr("led_show", lang), (138, 195, 124, 19))
        look.label(cr, tr("dpi_working", lang), (421, 195, 100, 20))
        look.label(cr, tr("cycle_switch", lang), (421, 275, 124, 20))
        look.label(cr, tr("led_type", lang), (420, 349, 124, 20))
        for i, mode in enumerate(LED_MODES):
            look.label(cr, tr("led." + mode, lang), MODE_TEXT[i], align="left")
        for i, (x, y, w, h) in enumerate(SPEED):
            look.label(cr, "%ds" % (i + 1), (x + 21, y, 26, h), align="left")
        level = self.profile.dpi[self.profile.effective_active_dpi()]
        look.label(cr, str(level.dpi), (430, 224, 80, 25), size=10)

        for i, (x, y, w, h) in enumerate(CYCLE):
            if self.lighting.cycle_mask & (1 << i):
                cr.set_source_rgb(*[c / 255 for c in CYCLE_COLORS[i]])
                cr.rectangle(x + 1, y + 1, w - 2, h - 2)
                cr.fill()
            elif not skinned:
                cr.set_source_rgb(0.3, 0.3, 0.3)
                cr.set_line_width(1)
                cr.rectangle(x + 0.5, y + 0.5, w - 1, h - 1)
                cr.stroke()
            hot = self.app.hover
            if hot is not None and hot.tag == ("cycle", i):
                cr.set_source_rgb(*look.RED)
                cr.set_line_width(2)
                cr.rectangle(x - 1, y - 1, w + 2, h + 2)
                cr.stroke()

        color, brightness = self.preview_color(self.app.clock())
        if skinned:
            self.app.skin.paint_preview(cr, PREVIEW, color)
            if brightness < 1:
                cr.set_source_rgba(0, 0, 0, 1 - brightness)
                cr.rectangle(*PREVIEW)
                cr.fill()
        else:
            glow = [c / 255 * brightness for c in color] if any(color) else (0.15, 0.15, 0.15)
            look.mouse_picture(cr, 150, 230, 130, 245, glow)
