"""The thorx9 window: 800x600, three tabs and five profiles like the official software."""

import json
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .. import device, model, service  # noqa: E402
from . import skin as look  # noqa: E402
from . import theme  # noqa: E402
from .canvas import Hotspot  # noqa: E402
from .page_advanced import AdvancedPage  # noqa: E402
from .page_base import BasePage  # noqa: E402
from .page_lighting import LightingPage  # noqa: E402
from .strings import tr  # noqa: E402

WIDTH, HEIGHT = 800, 600
PROFILE_BUTTONS = [(50, 506, 47, 25), (105, 506, 47, 25), (160, 506, 47, 25), (215, 506, 47, 25), (271, 506, 47, 25)]
TABS = [("base", (48, 115, 136, 33)), ("advanced", (185, 115, 135, 33)), ("lighting", (321, 115, 136, 33))]

CSS_SKIN = b"""
.thorx9-entry { background: #050505; color: #fff; border: 1px solid #3a3a3a; border-radius: 0;
                padding: 0 3px; min-height: 0; font: 9pt Arial; box-shadow: none; }
.thorx9-entry:focus { border-color: #d00; }
.thorx9-scroll { background: #0c0c0c; border: 1px solid #262626; }
.thorx9-list, .thorx9-list row { background: #0c0c0c; color: #fff; font: 9pt Arial; }
.thorx9-list row { padding: 1px 4px; min-height: 0; }
.thorx9-list row:selected { background: #c00000; }
menu, .menu { background: #2a2a2a; color: #fff; border: 1px solid #555; font: 9pt Arial; }
menu menuitem { padding: 3px 18px 3px 10px; }
menu menuitem:hover { background: #c00000; color: #fff; }
"""

# thorx9's own look (see theme.py)
CSS_THEME = b"""
.thorx9-entry { background: #16191e; color: #e9ebef; border: 1px solid #333740; border-radius: 4px;
                padding: 0 4px; min-height: 0; font: 9pt Ubuntu, "Noto Sans", Sans; box-shadow: none; }
.thorx9-entry:focus { border-color: #e3132a; }
.thorx9-scroll { background: #101216; border: 1px solid #262a31; border-radius: 6px; }
.thorx9-list, .thorx9-list row { background: #101216; color: #e9ebef; font: 9pt Ubuntu, "Noto Sans", Sans; }
.thorx9-list row { padding: 2px 6px; min-height: 0; border-radius: 4px; }
.thorx9-list row:hover { background: #1b1e24; }
.thorx9-list row:selected { background: #e3132a; color: #fff; }
menu, .menu { background: #15171c; color: #e9ebef; border: 1px solid #2d3139; border-radius: 6px;
              font: 9pt Ubuntu, "Noto Sans", Sans; padding: 4px 0; }
menu menuitem { padding: 5px 20px 5px 12px; }
menu menuitem:hover { background: #e3132a; color: #fff; }
menu menuitem:disabled { color: #5a5f69; }
"""


class App:
    def __init__(self, mouse=None, run_service=True):
        self.settings = model.load()
        self.editing = self.settings.profile.copy()
        self.mouse = mouse or device.Mouse()
        self.skin = look.Skin()
        self.hover = None
        self.pressed = None
        self.pointer = (-1, -1)
        self.status = ("", 0.0)
        self.started = time.monotonic()

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS_SKIN if self.skin.available else CSS_THEME)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window = Gtk.Window(title="Thor X9 Control")
        self.window.set_decorated(False)
        self.window.set_resizable(False)
        self.window.set_size_request(WIDTH, HEIGHT)
        self.window.set_position(Gtk.WindowPosition.CENTER)
        try:
            self.window.set_icon_from_file(theme.ICON)
        except GLib.Error:
            self.window.set_icon_name("input-mouse")
        self.window.connect("destroy", self.on_destroy)
        self.window.connect("key-press-event", lambda w, e: self.page.key_event(e, True))
        self.window.connect("key-release-event", lambda w, e: self.page.key_event(e, False))

        overlay = Gtk.Overlay()
        self.window.add(overlay)
        self.canvas = Gtk.DrawingArea()
        self.canvas.set_can_focus(True)
        self.canvas.set_size_request(WIDTH, HEIGHT)
        self.canvas.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK |
                               Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.canvas.connect("draw", lambda w, cr: self.paint(cr))
        self.canvas.connect("motion-notify-event", lambda w, e: self.on_motion(e.x, e.y))
        self.canvas.connect("button-press-event", self.on_press)
        self.canvas.connect("button-release-event", self.on_release)
        self.canvas.connect("leave-notify-event", lambda *_: self.set_hover(None))
        overlay.add(self.canvas)
        # The text fields and lists sit on a layer above the canvas. The layer catches
        # clicks only where its widgets are (see shape_layer); everywhere else they reach
        # the canvas. (GtkOverlay's pass-through also hides the widgets' own clicks on Wayland.)
        self.layer = layer = Gtk.Fixed()
        overlay.add_overlay(layer)
        layer.connect("size-allocate", lambda *_: GLib.idle_add(self.shape_layer))
        layer.connect("map", lambda *_: GLib.idle_add(self.shape_layer))

        self.pages = {p.name: p for p in (BasePage(self), AdvancedPage(self), LightingPage(self))}
        layer.put(self.pages["advanced"].box, 0, 0)
        self.page = self.pages["base"]
        self.common = self.build_common()

        # Media keys, shortcuts and macros are served by the background daemon, which keeps
        # running after the window closes. Start it if it is not running yet.
        if run_service and not service.service_running():
            service.start_daemon()
        GLib.timeout_add(100, self.tick)

        if self.mouse.connected():
            self.write_profile(self.settings.profile, quiet=True)
        else:
            self.notify(tr("not_found", self.settings.language), 10)

    def shape_layer(self):
        window = self.layer.get_window()
        if window is not None and self.layer.get_realized():
            window.input_shape_combine_region(self.layer_region(), 0, 0)
        return False

    def layer_region(self):
        """Where the widget layer takes clicks: the visible widgets of the shown page."""
        region = cairo.Region()
        for page_box in self.layer.get_children():
            if not page_box.get_visible():
                continue
            for child in page_box.get_children():
                if child.get_visible():
                    r = child.get_allocation()
                    region.union(cairo.RectangleInt(r.x, r.y, r.width, r.height))
        return region

    # -- common hotspots ----------------------------------------------------------------
    def build_common(self):
        lang = lambda: self.settings.language
        hs = []
        for name, rect in TABS:
            hs.append(Hotspot(rect, "tab", lambda n=name: self.show_page(n), lambda n=name: self.page.name == n,
                              text=lambda n=name: tr("tab." + n, lang())))
        hs.append(Hotspot((684, 18, 32, 32), "window", self.window.iconify, tag="minimize"))
        hs.append(Hotspot((719, 18, 32, 32), "window", self.window.close, tag="close"))
        hs.append(Hotspot((647, 92, 49, 14), "plain", lambda: self.set_language("ja"), lambda: lang() == "ja", tag="lang:日本語"))
        hs.append(Hotspot((710, 92, 49, 14), "plain", lambda: self.set_language("en"), lambda: lang() == "en", tag="lang:English"))
        for i, rect in enumerate(PROFILE_BUTTONS):
            hs.append(Hotspot(rect, "push", lambda i=i: self.switch_profile(i), lambda i=i: self.settings.current == i,
                              text=lambda i=i: model.PROFILE_NAMES[i][1 if lang() == "ja" else 0]))
        hs.append(Hotspot((65, 545, 75, 25), "push", self.export_profile, text=lambda: tr("export_cfg", lang())))
        hs.append(Hotspot((148, 544, 75, 25), "push", self.import_profile, text=lambda: tr("import_cfg", lang())))
        hs.append(Hotspot((228, 545, 99, 25), "push", self.reset_profile, text=lambda: tr("reset", lang())))
        hs.append(Hotspot((554, 544, 75, 25), "push", self.apply, text=lambda: tr("apply", lang())))
        hs.append(Hotspot((654, 544, 75, 25), "push", self.cancel, text=lambda: tr("cancel", lang())))
        return hs

    def hotspots(self):
        return self.page.hotspots + self.common

    def hotspot_at(self, x, y):
        return next((h for h in self.hotspots() if h.contains(x, y)), None)

    # -- state ----------------------------------------------------------------------------
    def clock(self):
        return time.monotonic() - self.started

    def redraw(self):
        self.canvas.queue_draw()

    def notify(self, text, seconds=4):
        GLib.idle_add(self._set_status, text, seconds)

    def _set_status(self, text, seconds):
        self.status = (text, time.monotonic() + seconds)
        self.redraw()

    def tick(self):
        if self.page.name in ("lighting", "advanced") or (self.status[0] and time.monotonic() > self.status[1]):
            if self.status[0] and time.monotonic() > self.status[1]:
                self.status = ("", 0.0)
            self.redraw()
        return True

    def save_settings(self):
        model.save(self.settings)

    def write_profile(self, profile, quiet=False):
        try:
            service.apply_profile(self.mouse, profile)
        except device.NotFound:
            self.notify(tr("not_found", self.settings.language), 8)
            return False
        except device.DeviceError as e:
            self.notify(str(e), 10)
            return False
        if not quiet:
            self.notify(tr("applied", self.settings.language))
        return True

    # -- actions ----------------------------------------------------------------------------
    def show_page(self, name):
        self.page.hide()
        self.page = self.pages[name]
        self.page.show()
        self.shape_layer()
        self.redraw()

    def set_language(self, lang):
        self.settings.language = lang
        self.save_settings()
        self.pages["advanced"].retranslate()
        self.redraw()

    def switch_profile(self, index):
        self.settings.current = index
        self.editing = self.settings.profile.copy()
        self.save_settings()
        self.write_profile(self.editing, quiet=True)
        self.redraw()

    def apply(self):
        if "left" not in self.editing.buttons:
            self.message(tr("need_left", self.settings.language), warning=True)
            return
        self.settings.profiles[self.settings.current] = self.editing.copy()
        self.save_settings()
        self.write_profile(self.editing)

    def cancel(self):
        self.editing = self.settings.profile.copy()
        self.redraw()

    def reset_profile(self):
        self.editing = model.factory_profiles()[self.settings.current]
        self.redraw()

    def export_profile(self):
        path = self.choose_file(True, tr("export_cfg", self.settings.language), "thorx9-profile.json")
        if not path:
            return
        used = {b[6:] for b in self.editing.buttons if b.startswith("macro:")}
        data = {"thorx9_profile": 1, "profile": self.editing.to_dict(),
                "macros": {n: m.to_dict() for n, m in self.settings.macros.items() if n in used}}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)

    def import_profile(self):
        path = self.choose_file(False, tr("import_cfg", self.settings.language))
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            self.editing = model.Profile.from_dict(data["profile"])
            for n, m in data.get("macros", {}).items():
                self.settings.macros[n] = model.Macro.from_dict(m)
            self.pages["advanced"].refresh_names()
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.message(str(e), warning=True)
        self.redraw()

    def choose_file(self, save, title, suggested=None):
        dlg = Gtk.FileChooserNative.new(title, self.window,
                                        Gtk.FileChooserAction.SAVE if save else Gtk.FileChooserAction.OPEN, None, None)
        flt = Gtk.FileFilter()
        flt.set_name("JSON")
        flt.add_pattern("*.json")
        dlg.add_filter(flt)
        if save:
            dlg.set_do_overwrite_confirmation(True)
            dlg.set_current_name(suggested or "thorx9.json")
        path = dlg.get_filename() if dlg.run() == Gtk.ResponseType.ACCEPT else None
        dlg.destroy()
        return path

    def message(self, text, warning=False):
        dlg = Gtk.MessageDialog(transient_for=self.window, modal=True,
                                message_type=Gtk.MessageType.WARNING if warning else Gtk.MessageType.INFO,
                                buttons=Gtk.ButtonsType.OK, text=text)
        dlg.run()
        dlg.destroy()

    # -- input ----------------------------------------------------------------------------
    def set_hover(self, h):
        if h is not self.hover:
            self.hover = h
            if h is not None and isinstance(h.tag, tuple) and h.tag[0] == "button":
                self.pages["base"].hover_button = h.tag[1]
            self.redraw()

    def on_motion(self, x, y):
        self.pointer = (x, y)
        if self.pressed and self.pressed.on_drag:
            self.pressed.on_drag(x, y)
        self.set_hover(self.hotspot_at(x, y))

    def on_press(self, _w, event):
        if event.button != 1:
            return False
        self.pointer = (event.x, event.y)
        h = self.hotspot_at(event.x, event.y)
        if h is None:
            if event.y < 110:
                self.window.begin_move_drag(event.button, int(event.x_root), int(event.y_root), event.time)
            return True
        self.pressed = h
        if h.on_drag:
            h.on_drag(event.x, event.y)
        self.redraw()
        return True

    def on_release(self, _w, event):
        h, self.pressed = self.pressed, None
        if h is not None and h.on_click and h.contains(event.x, event.y):
            h.on_click()
        self.redraw()
        return True

    # -- painting -------------------------------------------------------------------------
    def state(self, h):
        if (h is self.pressed and h.contains(*self.pointer)) or h.checked:
            return "active"
        return "hover" if h is self.hover else "normal"

    def paint(self, cr):
        name = self.page.name
        skinned = self.skin.available
        look.DEFAULT_FAMILY = "Arial" if skinned else theme.FONT
        if skinned:
            self.skin.paint_page(cr, name)
        else:
            theme.background(cr, WIDTH, HEIGHT, name)
            self.page.draw_lookalike(cr)

        base = self.pages["base"]
        for h in self.hotspots():
            st = self.state(h)
            if h.kind == "badge":
                st = "hover" if base.badge_highlighted(h.tag[1]) else "normal"
            elif h.kind == "dropdown" and st == "active":
                st = "hover"
            if skinned:
                if st != "normal" and h.kind != "hidden":
                    self.skin.paint_state(cr, name, h.rect, st)
            else:
                self.paint_lookalike(cr, h, st)
            if h.text:
                look.label(cr, h.text(), h.rect)
        self.page.draw(cr, skinned)
        text, until = self.status
        if text and time.monotonic() < until:
            look.label(cr, text, (20, 578, 760, 18), (1, 0.8, 0.2), 9, align="left")

    def paint_lookalike(self, cr, h, st):
        k = h.kind
        if k == "push":
            theme.push_button(cr, h.rect, st)
        elif k == "tab":
            theme.tab(cr, h.rect, st)
        elif k == "check":
            theme.checkbox(cr, h.rect, st == "active", st == "hover")
        elif k == "radio":
            theme.radio(cr, h.rect, st == "active", st == "hover")
        elif k == "dropdown":
            theme.dropdown(cr, h.rect, st)
        elif k == "badge":
            theme.badge(cr, h.rect, h.tag[1] + 1, st != "normal")
        elif k == "window":
            theme.window_button(cr, h.rect, h.tag, st)
        elif k == "plain" and isinstance(h.tag, str) and h.tag.startswith("lang:"):
            theme.language(cr, h.rect, h.tag[5:], st)

    def on_destroy(self, *_):
        Gtk.main_quit()


def main():
    app = App()
    app.window.show_all()
    for page in app.pages.values():
        if page is not app.page:
            page.hide()
    Gtk.main()
