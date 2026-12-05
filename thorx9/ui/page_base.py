"""Base Setting: button functions, wheel function, DPI levels."""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from .. import functions, model  # noqa: E402
from . import skin as look  # noqa: E402
from . import theme  # noqa: E402
from .canvas import Page  # noqa: E402
from .strings import tr  # noqa: E402

ROWS = [(277, 204 + 28 * i, 150, 25) for i in range(7)]
BADGES = [(91, 225, 20, 20), (125, 236, 20, 20), (156, 225, 20, 20), (53, 292, 22, 22),
          (58, 328, 20, 20), (136, 314, 20, 20), (139, 284, 20, 20)]
# The official picture labels the two buttons behind the wheel the wrong way round: the
# front one (nearer the wheel) is button 6, the rear one button 7 (checked on the mouse).
# thorx9's own look puts the numbers where the buttons are; the skin keeps its picture.
BADGES_THEME = BADGES[:5] + [BADGES[6], BADGES[5]]
COLS = [562, 589, 614, 640, 666, 692, 719]           # DPI chart column edges
CHART_BOTTOM, CELL = 457, 13
ENABLE = [(x, 267, 20, 30) for x in (565, 592, 618, 644, 670, 696)]
ACTIVE = [(x, 476, 17, 17) for x in (567, 594, 619, 645, 671, 697)]
SWATCH = [(x, 496, 19, 17) for x in (566, 593, 619, 645, 671, 697)]


class BasePage(Page):
    name = "base"

    def __init__(self, app):
        super().__init__(app)
        self.hover_button = None
        for i, r in enumerate(ROWS):
            self.add(r, "dropdown", on_click=lambda i=i: self.open_menu(i), tag=("button", i))
        for i, r in enumerate(BADGES if app.skin.available else BADGES_THEME):
            self.add(r, "badge", on_click=lambda i=i: self.open_menu(i), tag=("button", i))
        self.add((538, 183, 16, 16), "check", lambda: self.set_wheel("scroll"), lambda: self.profile.wheel == "scroll")
        self.add((607, 183, 16, 16), "check", lambda: self.set_wheel("volume"), lambda: self.profile.wheel == "volume")
        for i in range(6):
            self.add(ENABLE[i], "check", lambda i=i: self.toggle_level(i), lambda i=i: self.profile.dpi[i].enabled)
            self.add(ACTIVE[i], "radio", lambda i=i: self.set_active(i), lambda i=i: self.profile.active_dpi == i)
            self.add(SWATCH[i], "hidden", lambda i=i: self.pick_color(i), tag=("swatch", i))
            self.add((COLS[i], CHART_BOTTOM - 12 * CELL, COLS[i + 1] - COLS[i], 12 * CELL), "hidden",
                     on_drag=lambda x, y, i=i: self.drag_level(i, y), tag=("column", i))

    # -- actions ------------------------------------------------------------------------
    def set_wheel(self, mode):
        self.profile.wheel = mode
        self.changed()

    def toggle_level(self, i):
        levels = self.profile.dpi
        if levels[i].enabled and sum(l.enabled for l in levels) == 1:
            return
        levels[i].enabled = not levels[i].enabled
        self.profile.active_dpi = self.profile.effective_active_dpi()
        self.changed()

    def set_active(self, i):
        if self.profile.dpi[i].enabled:
            self.profile.active_dpi = i
            self.changed()

    def drag_level(self, i, y):
        self.profile.dpi[i].step = max(0, min(len(model.DPI_STEPS) - 1, int((CHART_BOTTOM - y) // CELL)))
        self.changed()

    def pick_color(self, i):
        dlg = Gtk.ColorChooserDialog(title="DPI%d" % (i + 1), transient_for=self.app.window)
        dlg.set_use_alpha(False)
        c = Gdk.RGBA()
        c.red, c.green, c.blue = [v / 255 for v in self.profile.dpi[i].color]
        c.alpha = 1.0
        dlg.set_rgba(c)
        if dlg.run() == Gtk.ResponseType.OK:
            c = dlg.get_rgba()
            self.profile.dpi[i].color = [round(c.red * 255), round(c.green * 255), round(c.blue * 255)]
        dlg.destroy()
        self.changed()

    def open_menu(self, row):
        menu = Gtk.Menu()
        lang = self.lang

        def entry(parent, fid):
            item = Gtk.MenuItem(label=functions.label(fid, lang))
            item.connect("activate", lambda *_: self.assign(row, fid))
            parent.append(item)

        for fid in functions.MENU_TOP:
            entry(menu, fid)
        for (en, ja), ids in functions.MENU_GROUPS:
            if ids is None:
                ids = ["macro:" + n for n in sorted(self.app.settings.macros)]
            group = Gtk.MenuItem(label=ja if lang == "ja" else en)
            sub = Gtk.Menu()
            for fid in ids:
                entry(sub, fid)
            group.set_submenu(sub)
            group.set_sensitive(bool(ids))
            menu.append(group)
        menu.show_all()
        x, y, w, h = ROWS[row]
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = x, y, w, h
        menu.popup_at_rect(self.app.canvas.get_window(), rect, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)

    def assign(self, row, fid):
        buttons = list(self.profile.buttons)
        buttons[row] = fid
        if "left" not in buttons:
            self.app.message(tr("need_left", self.lang), warning=True)
            return
        self.profile.buttons = buttons
        self.changed()

    # -- drawing ------------------------------------------------------------------------
    def badge_highlighted(self, i):
        return self.hover_button == i

    def draw_lookalike(self, cr):
        for i in range(7):
            theme.text(cr, str(i + 1), (248, ROWS[i][1], 20, 25), theme.ACCENT_HI, 13, True)
        theme.mouse(cr, 50, 165, 160, 310, theme.ACCENT)
        theme.field(cr, (530, 175, 166, 36))
        x0, x1, top = COLS[0], COLS[-1], CHART_BOTTOM - 12 * CELL
        theme.box(cr, (x0 - 1, top - 1, x1 - x0 + 2, 12 * CELL + 2), 3, (0.043, 0.047, 0.059), theme.FIELD_EDGE)
        cr.set_source_rgba(1, 1, 1, 0.06)
        cr.set_line_width(1)
        for j in range(1, 12):
            cr.move_to(x0, CHART_BOTTOM - CELL * j + 0.5)
            cr.line_to(x1, CHART_BOTTOM - CELL * j + 0.5)
        for x in COLS[1:-1]:
            cr.move_to(x + 0.5, top)
            cr.line_to(x + 0.5, CHART_BOTTOM)
        cr.stroke()
        for j, v in enumerate(model.DPI_STEPS):
            theme.text(cr, str(v), (518, CHART_BOTTOM - CELL * (j + 1), 34, CELL), theme.MUTED, 6, align="right")
        for i in range(6):
            theme.text(cr, "DPI%d" % (i + 1), (COLS[i] - 2, 461, 30, 12), theme.MUTED, 6, True)

    def draw(self, cr, skinned):
        lang = self.lang
        self.title(cr, "wheel_func", (540, 146, 106, 19), skinned, (540, 148, 146, 16))
        self.title(cr, "dpi_set", (540, 236, 106, 19), skinned, (540, 238, 146, 16))
        look.label(cr, tr("scroll", lang), (558, 181, 50, 20), align="left")
        look.label(cr, tr("volume", lang), (626, 181, 64, 20), align="left")
        for i, (x, y, w, h) in enumerate(ROWS):
            look.label(cr, functions.label(self.profile.buttons[i], lang), (x + 5, y, w - 26, h), align="left")
        for i, level in enumerate(self.profile.dpi):
            if not level.enabled:
                continue
            x0, x1 = COLS[i], COLS[i + 1]
            top = CHART_BOTTOM - CELL * (level.step + 1)
            cr.set_source_rgb(*[c / 255 for c in level.color])
            if skinned:
                cr.rectangle(x0 + 1, top, x1 - x0 - 1, CHART_BOTTOM - top)
            else:
                look.rounded_rect(cr, x0 + 2, top + 1, x1 - x0 - 3, CHART_BOTTOM - top - 1, 2)
            cr.fill()
            cr.set_source_rgba(0, 0, 0, 1 if skinned else 0.35)
            cr.set_line_width(1)
            for j in range(level.step + 1):
                cr.move_to(x0 + 1, CHART_BOTTOM - CELL * j - 12.5)
                cr.line_to(x1, CHART_BOTTOM - CELL * j - 12.5)
            cr.stroke()
        for i, (x, y, w, h) in enumerate(SWATCH):
            cr.set_source_rgb(*[c / 255 for c in self.profile.dpi[i].color])
            if skinned:
                cr.rectangle(x, y, w, h)
            else:
                look.rounded_rect(cr, x, y, w, h, 4)
            cr.fill()
        hot = self.app.hover
        if hot is not None and isinstance(hot.tag, tuple):
            kind, i = hot.tag
            if kind == "swatch":
                x, y, w, h = SWATCH[i]
                cr.set_source_rgb(*look.RED)
                cr.set_line_width(2)
                cr.rectangle(x - 1, y - 1, w + 2, h + 2)
                cr.stroke()
            elif kind == "column":
                look.label(cr, str(self.profile.dpi[i].dpi), (COLS[i] - 4, 287, 36, 12), (1, 0.85, 0.3), 7)
