"""Advanced Setting: pointer precision, wheel speed, fire speed, macro editor."""

import json

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from .. import keys, model  # noqa: E402
from . import skin as look  # noqa: E402
from . import theme  # noqa: E402
from .canvas import Page  # noqa: E402
from .strings import tr  # noqa: E402

POINTER = [(80 + 20 * i, 214, 14, 14) for i in range(10)]
WHEEL = [(80 + 20 * i, 294, 14, 14) for i in range(10)]
FIRE = (62, 370, 196, 20)
FIRE_VALUE = (267, 370, 43, 17)


class AdvancedPage(Page):
    name = "advanced"

    def __init__(self, app):
        super().__init__(app)
        for i, r in enumerate(POINTER):
            self.add(r, "hidden", lambda v=i + 1: self.set("pointer_speed", v))
        for i, r in enumerate(WHEEL):
            self.add(r, "hidden", lambda v=i + 1: self.set("wheel_speed", v))
        self.add((62, 366, 200, 26), "hidden", on_drag=lambda x, y: self.drag_fire(x))
        self.add((319, 361, 20, 16), "plain", lambda: self.step_fire(+10))
        self.add((319, 378, 24, 16), "plain", lambda: self.step_fire(-10))
        self.add((546, 183, 74, 25), "push", self.import_macros, text=lambda: tr("import", self.lang))
        self.add((546, 209, 74, 25), "push", self.export_macros, text=lambda: tr("export", self.lang))
        self.add((546, 286, 74, 25), "push", self.new_macro, text=lambda: tr("new", self.lang))
        self.add((546, 327, 74, 25), "push", self.delete_macro, text=lambda: tr("delete", self.lang))
        self.add((546, 370, 74, 25), "push", self.toggle_recording, lambda: self.recording,
                 text=lambda: tr("stop" if self.recording else "record", self.lang))
        self.add((546, 411, 74, 25), "push", self.save_macro, text=lambda: tr("save", self.lang))
        self.add((631, 413, 16, 16), "check", self.toggle_while_held, lambda: self.macro.mode == "while-held")
        self.add((631, 433, 16, 16), "check", self.toggle_repeat, lambda: self.repeat_on)

        self.macro = model.Macro()
        self.repeat_on = False
        self.recording = False
        self.last_event_time = None
        self._quiet = False
        self.build_widgets()

    # -- sliders ------------------------------------------------------------------------
    def set(self, key, value):
        setattr(self.profile, key, value)
        self.changed()

    def drag_fire(self, x):
        self.profile.fire_ms = max(0, min(300, round((x - FIRE[0]) / FIRE[2] * 300)))
        self.changed()

    def step_fire(self, delta):
        self.profile.fire_ms = max(0, min(300, self.profile.fire_ms + delta))
        self.changed()

    # -- macro widgets ------------------------------------------------------------------
    def build_widgets(self):
        self.box = Gtk.Fixed()

        def entry(rect, editable=True):
            e = Gtk.Entry()
            e.get_style_context().add_class("thorx9-entry")
            e.set_has_frame(False)
            e.set_width_chars(1)
            e.set_size_request(rect[2], rect[3])
            e.set_editable(editable)
            e.set_can_focus(editable)
            self.box.put(e, rect[0], rect[1])
            return e

        def listbox(rect):
            sw = Gtk.ScrolledWindow()
            sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            sw.set_size_request(rect[2], rect[3])
            sw.get_style_context().add_class("thorx9-scroll")
            lb = Gtk.ListBox()
            lb.get_style_context().add_class("thorx9-list")
            sw.add(lb)
            self.box.put(sw, rect[0], rect[1])
            return lb

        self.name_entry = entry((417, 207, 119, 17))
        self.names = listbox((417, 272, 120, 176))
        self.names.connect("row-selected", self.on_name_selected)
        self.steps = listbox((631, 163, 120, 224))
        self.steps.connect("row-selected", self.on_step_selected)
        self.steps.connect("key-press-event", self.on_steps_key)
        self.delay_entry = entry((632, 394, 52, 15))
        self.delay_entry.connect("changed", self.on_delay_edited)
        self.total_entry = entry((692, 394, 52, 15), editable=False)
        self.repeat_entry = entry((699, 458, 52, 16))
        self.repeat_entry.set_text("1")
        self.repeat_entry.connect("changed", self.on_repeat_edited)
        self.box.show_all()
        self.refresh_names()
        self.refresh_steps()
        self.retranslate()

    def retranslate(self):
        self.delay_entry.set_tooltip_text(tr("step_delay", self.lang))
        self.total_entry.set_tooltip_text(tr("total_time", self.lang))

    def show(self):
        self.box.show()

    def hide(self):
        if self.recording:
            self.toggle_recording()
        self.box.hide()

    def refresh_names(self):
        for row in self.names.get_children():
            self.names.remove(row)
        for name in sorted(self.app.settings.macros):
            self.names.add(Gtk.Label(label=name, xalign=0))
        self.names.show_all()

    @staticmethod
    def step_text(step):
        return "%s %s   %dms" % ("↓" if step.down else "↑", keys.usage_label(step.usage), step.delay_ms)

    def refresh_steps(self, select=None):
        for row in self.steps.get_children():
            self.steps.remove(row)
        for step in self.macro.steps:
            self.steps.add(Gtk.Label(label=self.step_text(step), xalign=0))
        self.steps.show_all()
        self.total_entry.set_text(str(self.macro.duration_ms))
        if select is not None and 0 <= select < len(self.macro.steps):
            self.steps.select_row(self.steps.get_row_at_index(select))

    def load_macro(self, name, macro):
        self.macro = model.Macro.from_dict(macro.to_dict())
        self.repeat_on = macro.mode == "once" and macro.repeat > 1
        self.name_entry.set_text(name)
        self.repeat_entry.set_text(str(macro.repeat))
        self.refresh_steps()
        self.changed()

    # -- macro events -------------------------------------------------------------------
    def on_name_selected(self, _lb, row):
        if row is not None:
            name = row.get_child().get_text()
            if name in self.app.settings.macros:
                self.load_macro(name, self.app.settings.macros[name])

    def on_step_selected(self, _lb, row):
        if row is not None:
            self._quiet = True
            self.delay_entry.set_text(str(self.macro.steps[row.get_index()].delay_ms))
            self._quiet = False

    def on_delay_edited(self, entry):
        row = self.steps.get_selected_row()
        if self._quiet or row is None:
            return
        try:
            value = max(0, min(60000, int(entry.get_text() or 0)))
        except ValueError:
            return
        step = self.macro.steps[row.get_index()]
        step.delay_ms = value
        row.get_child().set_text(self.step_text(step))
        self.total_entry.set_text(str(self.macro.duration_ms))

    def on_steps_key(self, _w, event):
        from gi.repository import Gdk
        row = self.steps.get_selected_row()
        if event.keyval in (Gdk.KEY_Delete, Gdk.KEY_BackSpace) and row is not None and not self.recording:
            i = row.get_index()
            del self.macro.steps[i]
            self.refresh_steps(select=min(i, len(self.macro.steps) - 1))
            return True
        return False

    def on_repeat_edited(self, entry):
        try:
            self.macro.repeat = max(1, min(9999, int(entry.get_text())))
        except ValueError:
            pass

    def toggle_while_held(self):
        self.macro.mode = "once" if self.macro.mode == "while-held" else "while-held"
        if self.macro.mode == "while-held":
            self.repeat_on = False
        self.changed()

    def toggle_repeat(self):
        self.repeat_on = not self.repeat_on
        if self.repeat_on:
            self.macro.mode = "once"
        self.changed()

    def new_macro(self):
        if self.recording:
            self.toggle_recording()
        self.names.unselect_all()
        self.macro = model.Macro()
        self.repeat_on = False
        self.name_entry.set_text("")
        self.repeat_entry.set_text("1")
        self.refresh_steps()
        self.name_entry.grab_focus()
        self.changed()

    def toggle_recording(self):
        self.recording = not self.recording
        if self.recording:
            self.macro.steps = []
            self.last_event_time = None
            self.refresh_steps()
            self.app.canvas.grab_focus()
        self.changed()

    def key_event(self, event, pressed):
        if not self.recording:
            return False
        usage = keys.usage_from_evdev(event.hardware_keycode - 8)
        if usage is None:
            return True
        held = {}
        for s in self.macro.steps:
            held[s.usage] = s.down
        if pressed and held.get(usage):
            return True  # keyboard auto-repeat
        delay = 0 if self.last_event_time is None else max(0, event.time - self.last_event_time)
        self.last_event_time = event.time
        self.macro.steps.append(model.MacroStep(usage, pressed, int(delay)))
        self.refresh_steps(select=len(self.macro.steps) - 1)
        return True

    def save_macro(self):
        if self.recording:
            self.toggle_recording()
        name = self.name_entry.get_text().strip()
        if not name:
            self.name_entry.grab_focus()
            return
        if not self.repeat_on and self.macro.mode == "once":
            self.macro.repeat = 1
        self.app.settings.macros[name] = model.Macro.from_dict(self.macro.to_dict())
        self.app.save_settings()
        self.refresh_names()

    def delete_macro(self):
        row = self.names.get_selected_row()
        name = row.get_child().get_text() if row else self.name_entry.get_text().strip()
        if name not in self.app.settings.macros:
            return
        del self.app.settings.macros[name]
        for p in self.app.settings.profiles + [self.app.editing]:
            p.buttons = ["disabled" if b == "macro:" + name else b for b in p.buttons]
        self.app.save_settings()
        self.new_macro()
        self.refresh_names()

    def export_macros(self):
        path = self.app.choose_file(True, tr("export", self.lang), "thorx9-macros.json")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"thorx9_macros": 1, "macros": {n: m.to_dict() for n, m in self.app.settings.macros.items()}},
                          f, indent=1, ensure_ascii=False)

    def import_macros(self):
        path = self.app.choose_file(False, tr("import", self.lang))
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for n, m in data.get("macros", {}).items():
                self.app.settings.macros[n] = model.Macro.from_dict(m)
            self.app.save_settings()
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.app.message(str(e), warning=True)
        self.refresh_names()

    # -- drawing ------------------------------------------------------------------------
    def draw_lookalike(self, cr):
        for row in (POINTER, WHEEL):
            y = row[0][1] + row[0][3] / 2
            for i, (x, _, w, _) in enumerate(row):
                theme.text(cr, str(i + 1), (x - 3, y + 11, w + 6, 12), theme.MUTED, 6)
        for v in range(0, 301, 50):
            theme.text(cr, str(v), (54 + v * 196 / 300, 386, 16, 10), theme.MUTED, 6)

    def draw(self, cr, skinned):
        lang = self.lang
        for key, rect, own in (("pointer", (117, 177, 126, 19), (64, 179, 300, 16)),
                               ("wheel_speed", (117, 257, 126, 19), (64, 259, 300, 16)),
                               ("fire_speed", (117, 345, 126, 19), (64, 341, 300, 16)),
                               ("macro_name", (415, 177, 106, 19), (417, 181, 120, 16)),
                               ("macro_list", (415, 245, 106, 19), (417, 249, 120, 16)),
                               ("key_list", (630, 137, 106, 19), (631, 140, 120, 16))):
            self.title(cr, key, rect, skinned, own)
        look.label(cr, tr("while_held", lang), (652, 412, 120, 18), align="left")
        look.label(cr, tr("repeat_on", lang), (652, 432, 100, 18), align="left")
        look.label(cr, tr("repeat_times", lang), (630, 456, 68, 19), align="left")
        ms = self.profile.fire_ms
        if not skinned:
            self.draw_controls(cr, ms)
            self.draw_recording(cr)
            return
        look.slider_thumb(cr, POINTER[self.profile.pointer_speed - 1])
        look.slider_thumb(cr, WHEEL[self.profile.wheel_speed - 1])
        cr.set_source_rgb(0.9, 0.05, 0.05)
        look.rounded_rect(cr, 63, 374, max(3, 194 * ms / 300), 4, 2)
        cr.fill()
        x, y, w, h = FIRE_VALUE
        cr.set_source_rgb(0, 0, 0)
        cr.rectangle(x, y, w, h)
        cr.fill()
        cr.set_source_rgb(*look.RED)
        cr.set_line_width(1)
        cr.rectangle(x + 0.5, y + 0.5, w - 1, h - 1)
        cr.stroke()
        look.label(cr, "%dms" % ms, FIRE_VALUE)
        self.draw_recording(cr)

    def draw_controls(self, cr, ms):
        """Sliders and fire speed in thorx9's own look."""
        for row, value in ((POINTER, self.profile.pointer_speed), (WHEEL, self.profile.wheel_speed)):
            (x0, y, w, h), x1 = row[0], row[-1][0] + row[-1][2] / 2
            cx0, cy = x0 + w / 2, y + h / 2
            theme.track(cr, cx0 - 6, x1 + 6, cy, (value - 1) / (len(row) - 1))
            x, _, w, _ = row[value - 1]
            theme.thumb(cr, x + w / 2, cy)
        fx, fy, fw, fh = FIRE
        theme.track(cr, fx, fx + fw, 376, ms / 300)
        theme.thumb(cr, fx + fw * min(ms, 300) / 300, 376)
        x, y, w, h = FIRE_VALUE
        theme.field(cr, (x, y - 1, w + 4, h + 2), theme.ACCENT)
        theme.text(cr, "%d ms" % ms, (x, y - 1, w + 4, h + 2), theme.TEXT, 8, True)
        hot = self.app.hover
        for rect, up in (((319, 361, 20, 16), True), ((319, 378, 24, 16), False)):
            theme.stepper(cr, (rect[0], rect[1], 22, 16), up, hot is not None and hot.rect == rect)

    def draw_recording(self, cr):
        if self.recording and int(self.app.clock() * 2) % 2:
            cr.set_source_rgb(1, 0.1, 0.1)
            cr.arc(625, 382, 4, 0, 6.3)
            cr.fill()
