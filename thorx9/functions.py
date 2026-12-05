"""Everything a mouse button can do.

A button function is identified by a short string that is stored in the config
file, e.g. ``"left"``, ``"media:mute"``, ``"shortcut:copy"`` or ``"macro:My macro"``.

* *firmware* functions are executed by the mouse itself;
* *media*, *shortcut* and *macro* functions are executed by the host: the mouse
  reports the press and thorx9 asks the mouse to send the key(s)
  (see :mod:`thorx9.service`).
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple

from . import keys


@dataclass(frozen=True)
class Function:
    id: str
    en: str
    ja: str
    firmware: int = 0x00             # code for report 07 10; 0 = handled by the host
    consumer: Optional[int] = None   # HID consumer usage (media)
    combo: Tuple[int, ...] = field(default_factory=tuple)  # keyboard usages (shortcut)

    def label(self, lang="en"):
        return self.ja if lang == "ja" else self.en

    @property
    def host_side(self):
        return self.firmware == 0


K = keys.USAGE

CATALOG = [
    # basic, run by the mouse
    Function("left", "Left Button", "左ボタン", 0x01),
    Function("middle", "Mid Button", "ホイールボタン", 0x02),
    Function("right", "Right Button", "右ボタン", 0x03),
    Function("back", "Back", "戻る", 0x04),
    Function("forward", "Forward", "進む", 0x05),
    Function("dpi-loop", "DPI Loop", "DPI切替", 0x06),
    # "Extent" group, run by the mouse
    Function("show-desktop", "Show Desktop", "デスクトップへ戻し", 0x07),
    Function("double-click", "Double click", "ダブルクリック", 0x08),
    Function("fire", "Fire", "連打", 0x09),
    Function("disabled", "off", "無効", 0x0A),
    Function("dpi-up", "DPI+", "DPI+", 0x0B),
    Function("dpi-down", "DPI-", "DPI-", 0x0C),
    # media keys, run by the host through the mouse
    Function("media:browser", "Browser", "Web ブラウザ", consumer=0x0196),
    Function("media:player", "Player", "メディアプレーヤー", consumer=0x0183),
    Function("media:mail", "Mail", "Eメール", consumer=0x018A),
    Function("media:volume-up", "Vol+", "ボリューム＋", consumer=0x00E9),
    Function("media:volume-down", "Vol-", "ボリューム－", consumer=0x00EA),
    Function("media:previous", "Previous", "前の曲へ", consumer=0x00B6),
    Function("media:next", "Next", "次の曲へ", consumer=0x00B5),
    Function("media:mute", "Mute", "ミュート", consumer=0x00E2),
    Function("media:play-pause", "Play/Pause", "再生/停止", consumer=0x00CD),
    Function("media:calculator", "Calculator", "電卓", consumer=0x0192),
    # shortcuts, run by the host through the mouse
    Function("shortcut:copy", "Copy", "コピー", combo=(K["LCtrl"], K["C"])),
    Function("shortcut:paste", "Paste", "貼り付け", combo=(K["LCtrl"], K["V"])),
    Function("shortcut:select-all", "Select All", "全て選択", combo=(K["LCtrl"], K["A"])),
    Function("shortcut:undo", "Undo", "取り消し", combo=(K["LCtrl"], K["Z"])),
    Function("shortcut:find", "Find", "検索", combo=(K["LCtrl"], K["F"])),
    Function("shortcut:close-window", "Close Window", "ウィンドウを閉じる", combo=(K["LAlt"], K["F4"])),
    Function("shortcut:my-computer", "My Computer", "マイコンピュータ", combo=(K["LSuper"], K["E"])),
    Function("shortcut:lock", "Lock PC", "画面ロック", combo=(K["LSuper"], K["L"])),
]
BY_ID = {f.id: f for f in CATALOG}

# Menu layout of the official software.
MENU_TOP = ["left", "middle", "right", "back", "forward", "dpi-loop"]
MENU_GROUPS = [
    (("Extent", "エクスパンド"), ["show-desktop", "double-click", "fire", "disabled", "dpi-up", "dpi-down"]),
    (("Media", "マルチメディア"), [f.id for f in CATALOG if f.id.startswith("media:")]),
    (("Macro", "マクロ命令"), None),  # filled with the saved macros
    (("ShortCut", "ショートカットキー"), [f.id for f in CATALOG if f.id.startswith("shortcut:")]),
]


def is_macro(fid):
    return fid.startswith("macro:")


def macro_name(fid):
    return fid[len("macro:"):]


def label(fid, lang="en"):
    if is_macro(fid):
        return macro_name(fid)
    f = BY_ID.get(fid)
    return f.label(lang) if f else fid


def firmware_code(fid):
    f = BY_ID.get(fid)
    return f.firmware if f else 0x00
