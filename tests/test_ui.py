"""Smoke test of the window: hover and paint every control on every tab, with and
without the skin. Needs a display (skipped otherwise)."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thorx9 import model  # noqa: E402

# never touch the real ~/.config/thorx9 (model may already be imported by another test module)
model.CONFIG_DIR = tempfile.mkdtemp(prefix="thorx9-test-")
model.CONFIG_FILE = os.path.join(model.CONFIG_DIR, "config.json")

try:
    import cairo
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    HAVE_GTK = Gtk.init_check(sys.argv)[0]
except (ImportError, ValueError):
    HAVE_GTK = False


class FakeMouse:
    def __init__(self):
        self.sent = []

    def connected(self):
        return True

    def send(self, reports):
        self.sent.extend(reports)


@unittest.skipUnless(HAVE_GTK, "needs GTK and a display")
class WindowSmoke(unittest.TestCase):
    def make_app(self):
        from thorx9 import service
        service.set_pointer_speed = lambda level: None
        from thorx9.ui.app import App
        app = App(mouse=FakeMouse(), run_service=False)
        app.message = lambda *a, **k: None
        return app

    def paint(self, app):
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 800, 600)
        app.paint(cairo.Context(surface))

    def hover_everything(self, app):
        for name in ("base", "advanced", "lighting"):
            app.show_page(name)
            for h in list(app.hotspots()):
                x, y, w, hh = h.rect
                app.on_motion(x + w / 2, y + hh / 2)
                self.paint(app)
            app.on_motion(-1, -1)
            self.paint(app)

    def test_hover_and_paint_with_skin_or_lookalike(self):
        self.hover_everything(self.make_app())

    def test_hover_and_paint_lookalike(self):
        os.environ["THORX9_NO_SKIN"] = "1"
        try:
            self.hover_everything(self.make_app())
        finally:
            del os.environ["THORX9_NO_SKIN"]

    def test_widget_layer_takes_clicks_only_over_its_widgets(self):
        app = self.make_app()
        app.window.show_all()
        app.show_page("advanced")
        while Gtk.events_pending():
            Gtk.main_iteration()
        region = app.layer_region()
        for x, y in ((470, 296), (470, 215), (690, 270)):   # name list, name field, key list
            self.assertTrue(region.contains_point(x, y), (x, y))
        for x, y in ((583, 340), (591, 556), (98, 131)):     # Delete, Apply, Base tab
            self.assertFalse(region.contains_point(x, y), (x, y))
        app.show_page("base")
        self.assertTrue(app.layer_region().is_empty())
        app.window.destroy()

    def test_service_running_detects_lock_holder(self):
        from thorx9 import service
        self.assertFalse(service.service_running())
        holder = service.ServiceLock()
        self.assertTrue(holder.owned)
        self.assertTrue(service.service_running())
        holder.release()
        self.assertFalse(service.service_running())

    def test_apply_writes_full_profile(self):
        app = self.make_app()
        app.mouse.sent.clear()
        app.apply()
        self.assertEqual(len(app.mouse.sent), 22)


if __name__ == "__main__":
    unittest.main()
