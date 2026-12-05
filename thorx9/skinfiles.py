"""Locating and importing the official software's skin images (no GTK needed)."""

import os
import shutil

from . import model

OFFICIAL_DIR = "FANTECH X9 Gaming Mouse"


def candidates():
    """Where the window looks for the official skin. It is opt-in: only a skin the user
    imported (or pointed to) is used, never one found in a Wine install by itself."""
    return [
        os.environ.get("THORX9_SKIN_DIR"),
        os.path.join(model.CONFIG_DIR, "skin"),
    ]


def wine_installs():
    """Official software installed with Wine, for `thorx9 import-skin` without a path."""
    return [os.path.expanduser(p % OFFICIAL_DIR) for p in (
        "~/.wine-fantech/drive_c/Program Files (x86)/%s",
        "~/.wine/drive_c/Program Files (x86)/%s",
        "~/.wine/drive_c/Program Files/%s",
    )]


def find_skin_dir():
    if os.environ.get("THORX9_NO_SKIN"):
        return None
    for d in candidates():
        if d and os.path.isfile(os.path.join(d, "main_normal.jpg")):
            return d
    return None


def import_skin(path):
    src = os.path.join(path, "skins") if os.path.isdir(os.path.join(path, "skins")) else path
    if not os.path.isfile(os.path.join(src, "main_normal.jpg")):
        raise SystemExit("no skin in %s (main_normal.jpg missing)" % path)
    dst = os.path.join(model.CONFIG_DIR, "skin")
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        if name.lower().endswith(".jpg"):
            shutil.copy2(os.path.join(src, name), dst)
    return dst


def remove_skin():
    """Delete the imported skin; returns False if there was none."""
    dst = os.path.join(model.CONFIG_DIR, "skin")
    if not os.path.isdir(dst):
        return False
    shutil.rmtree(dst)
    return True
