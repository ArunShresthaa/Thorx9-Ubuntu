"""LED Setting: lighting mode, cycle speed, cycle colours, live preview."""

import math

from .. import model  # noqa: F401
from ..model import CYCLE_COLORS, LED_MODES
from . import skin as look
from . import theme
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
        theme.field(cr, (427, 222, 150, 30))
        theme.box(cr, (427, 374, 280, 81), 6, theme.FIELD, theme.FIELD_EDGE)
        cr.set_source_rgba(1, 1, 1, 0.07)
        cr.rectangle(519, 380, 1, 69)
        cr.fill()

    def draw(self, cr, skinned):
        lang = self.lang
        self.title(cr, "led_show", (138, 195, 124, 19), skinned, (48, 197, 340, 16))
        self.title(cr, "dpi_working", (421, 195, 100, 20), skinned, (427, 197, 150, 16))
        self.title(cr, "cycle_switch", (421, 275, 124, 20), skinned, (422, 277, 167, 16))
        self.title(cr, "led_type", (420, 349, 124, 20), skinned, (427, 351, 280, 16))
        for i, mode in enumerate(LED_MODES):
            look.label(cr, tr("led." + mode, lang), MODE_TEXT[i], align="left")
        for i, (x, y, w, h) in enumerate(SPEED):
            look.label(cr, "%ds" % (i + 1), (x + 21, y, 26, h), align="left")
        level = self.profile.dpi[self.profile.effective_active_dpi()]
        if skinned:
            look.label(cr, str(level.dpi), (430, 224, 80, 25), size=10)
        else:
            theme.text(cr, "%d DPI" % level.dpi, (427, 222, 150, 30), theme.TEXT, 12, True)

        for i, (x, y, w, h) in enumerate(CYCLE):
            on = self.lighting.cycle_mask & (1 << i)
            if skinned:
                if on:
                    cr.set_source_rgb(*[c / 255 for c in CYCLE_COLORS[i]])
                    cr.rectangle(x + 1, y + 1, w - 2, h - 2)
                    cr.fill()
            elif on:
                theme.box(cr, (x + 1, y + 1, w - 2, h - 2), 4, tuple(c / 255 for c in CYCLE_COLORS[i]))
            else:
                theme.box(cr, (x + 1, y + 1, w - 2, h - 2), 4, theme.FIELD, theme.FIELD_EDGE)
                cr.set_source_rgb(*[c / 255 for c in CYCLE_COLORS[i]])
                cr.arc(x + w / 2, y + h / 2, 2.5, 0, 6.3)
                cr.fill()
            hot = self.app.hover
            if hot is not None and hot.tag == ("cycle", i):
                cr.set_source_rgb(*(look.RED if skinned else theme.TEXT))
                cr.set_line_width(2 if skinned else 1.5)
                if skinned:
                    cr.rectangle(x - 1, y - 1, w + 2, h + 2)
                else:
                    look.rounded_rect(cr, x - 1, y - 1, w + 2, h + 2, 5)
                cr.stroke()

        color, brightness = self.preview_color(self.app.clock())
        if skinned:
            self.app.skin.paint_preview(cr, PREVIEW, color)
            if brightness < 1:
                cr.set_source_rgba(0, 0, 0, 1 - brightness)
                cr.rectangle(*PREVIEW)
                cr.fill()
        else:
            light = [c / 255 * brightness for c in color] if any(color) else (0, 0, 0)
            theme.mouse(cr, 155, 232, 130, 245, light)
