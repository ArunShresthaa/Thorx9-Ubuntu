"""Locating and importing the official software's skin images (no GTK needed)."""

import os
import shutil

from . import model

OFFICIAL_DIR = "FANTECH X9 Gaming Mouse"


def candidates():
    return [
        os.environ.get("THORX9_SKIN_DIR"),
        os.path.join(model.CONFIG_DIR, "skin"),
        os.path.expanduser("~/.wine-fantech/drive_c/Program Files (x86)/%s/skins" % OFFICIAL_DIR),
        os.path.expanduser("~/.wine/drive_c/Program Files (x86)/%s/skins" % OFFICIAL_DIR),
        os.path.expanduser("~/.wine/drive_c/Program Files/%s/skins" % OFFICIAL_DIR),
    ]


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
