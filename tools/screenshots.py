#!/usr/bin/python3
"""Render the README screenshots from the real window: python3 tools/screenshots.py

Uses thorx9's own look (never the official skin), a throwaway config and no mouse.
Needs a display (on a server: xvfb-run python3 tools/screenshots.py).
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "screenshots")
os.environ["THORX9_NO_SKIN"] = "1"
sys.path.insert(0, ROOT)

import cairo  # noqa: E402
import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from thorx9 import model, service  # noqa: E402

model.CONFIG_DIR = tempfile.mkdtemp(prefix="thorx9-shots-")
model.CONFIG_FILE = os.path.join(model.CONFIG_DIR, "config.json")
service.set_pointer_speed = lambda level: None

from thorx9.ui.app import App  # noqa: E402


class NoMouse:
    def connected(self):
        return True

    def send(self, reports):
        pass


def settle(ms=400):
    """Let GTK lay out and restyle the widgets (selection colours update on the frame clock)."""
    GLib.timeout_add(ms, Gtk.main_quit)
    Gtk.main()


def main():
    app = App(mouse=NoMouse(), run_service=False)
    # a profile that shows off the different kinds of functions
    p = app.editing
    p.buttons[3:7] = ["media:play-pause", "shortcut:copy", "dpi-up", "macro:Build combo"]
    p.fire_ms = 90
    p.pointer_speed = 6
    app.settings.macros["Build combo"] = model.Macro(
        [model.MacroStep(u, d, t) for u, d, t in ((0x14, True, 0), (0x14, False, 35), (0x1A, True, 40),
                                                   (0x1A, False, 30), (0x08, True, 45), (0x08, False, 30))])
    app.settings.macros["Quick chat"] = model.Macro()
    adv = app.pages["advanced"]
    adv.refresh_names()
    app.window.show_all()
    adv.hide()
    os.makedirs(OUT, exist_ok=True)

    shots = [("base", "base", None), ("advanced", "advanced", 0), ("lighting", "lighting", None)]
    for name, page, macro_row in shots:
        app.show_page(page)
        if macro_row is not None:
            adv.names.select_row(adv.names.get_row_at_index(macro_row))
        settle()
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 800, 600)
        app.window.draw(cairo.Context(surface))
        path = os.path.join(OUT, name + ".png")
        surface.write_to_png(path)
        print(path)


if __name__ == "__main__":
    main()
