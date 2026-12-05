"""Hotspots: clickable regions of a skinned page."""


class Hotspot:
    """A rectangle that reacts to the mouse.

    kind     how it is drawn without a skin: push, tab, check, radio, dropdown,
             badge, window, plain (no own drawing) or hidden (not painted at all)
    on_click called on release inside the hotspot
    is_on    returns True when the control is checked/selected
    on_drag  called with (x, y) on press and while dragging
    """

    def __init__(self, rect, kind="push", on_click=None, is_on=None, on_drag=None, text=None, tag=None):
        self.rect = rect
        self.kind = kind
        self.on_click = on_click
        self.is_on = is_on
        self.on_drag = on_drag
        self.text = text      # callable returning the caption, or None
        self.tag = tag

    def contains(self, x, y):
        rx, ry, rw, rh = self.rect
        return rx <= x < rx + rw and ry <= y < ry + rh

    @property
    def checked(self):
        return bool(self.is_on and self.is_on())


class Page:
    """One tab of the window."""

    name = ""

    def __init__(self, app):
        self.app = app
        self.hotspots = []

    # helpers for subclasses
    def title(self, cr, key, rect, skinned, own_rect=None):
        """A group heading: text on the skin's ribbon, or thorx9's own section heading."""
        from . import skin as look, theme
        from .strings import tr
        if skinned:
            look.label(cr, tr(key, self.lang), rect)
        else:
            theme.section(cr, tr(key, self.lang), own_rect or rect)

    def add(self, *args, **kwargs):
        h = Hotspot(*args, **kwargs)
        self.hotspots.append(h)
        return h

    @property
    def profile(self):
        return self.app.editing

    @property
    def lang(self):
        return self.app.settings.language

    def changed(self):
        self.app.redraw()

    # hooks
    def draw_lookalike(self, cr):
        """Static decoration painted when no skin is available."""

    def draw(self, cr, skinned):
        """Dynamic content painted on top of the background and the hotspots."""

    def show(self):
        pass

    def hide(self):
        pass

    def key_event(self, event, pressed):
        return False
