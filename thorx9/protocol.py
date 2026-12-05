"""Wire protocol of the Fantech X9 Thor (USB 18f8:1086 / 18f8:0fc0).

All commands are 8-byte HID *feature* reports with report id 7, sent to
interface 1 of the mouse:

=======================  ======================================================
``07 10 btn func``       button ``btn`` performs firmware function ``func``
                         (0 = report presses to the host instead)
``07 11 w``              wheel: 0 scroll, 1 volume
``07 12 00 t``           fire / auto-click interval, ``t = ms // 8``
``07 13 mask mode``      lighting: 7-colour cycle mask and mode byte
``07 09 act lvl en``     DPI level: ``act = 0x40|active``,
                         ``lvl = code<<4 | (8+level)``, ``en`` = enabled mask
``07 14 a b en``         DPI level colour, 4-bit channels stored inverted
``07 15 k1..k6``         mouse sends a keyboard report with these usages
``07 16 00 ff``          end of a key sequence
``07 17 hi lo``          mouse sends consumer (media) usage ``hi<<8|lo``
=======================  ======================================================

When a button is assigned function 0 the mouse sends the vendor input report
``06 (f0|btn) flags`` on press (``flags & 0x80`` = release).
"""

from . import functions
from .model import CYCLE_COLORS  # noqa: F401  (re-exported for convenience)

REPORT_ID = 0x07
BUTTON_IDS = [0x01, 0x02, 0x03, 0x05, 0x04, 0x08, 0x06]   # UI buttons 1..7
DPI_CODES = [0x1, 0x2, 0x3, 0x4, 0x5, 0x6, 0x7, 0x9, 0xB, 0xD, 0xE, 0xF]
BUTTON_EVENT_REPORT = 0x06


def report(*payload):
    data = list(payload)[:7]
    return bytes([REPORT_ID] + data + [0] * (7 - len(data)))


def button_cmd(index, function_id):
    return report(0x10, BUTTON_IDS[index], functions.firmware_code(function_id))


def wheel_cmd(mode):
    return report(0x11, 1 if mode == "volume" else 0)


def fire_cmd(ms):
    return report(0x12, 0x00, max(0, min(300, int(ms))) // 8)


def lighting_byte(lighting):
    speed = 6 - max(1, min(6, lighting.seconds))
    return {"fixed": 0x80 | speed, "cyclic": 0x90 | speed, "static": 0x86}.get(lighting.mode, 0x87)


def lighting_cmd(lighting):
    return report(0x13, lighting.cycle_mask & 0x7F, lighting_byte(lighting))


def enabled_mask(profile):
    return sum(1 << i for i, level in enumerate(profile.dpi) if level.enabled)


def dpi_cmd(profile, index):
    level = profile.dpi[index]
    return report(0x09, 0x40 | profile.effective_active_dpi(), (DPI_CODES[level.step] << 4) | (8 + index),
                  enabled_mask(profile))


def color_cmd(profile, index):
    r, g, b = [(255 - max(0, min(255, int(c)))) // 16 for c in profile.dpi[index].color]
    return report(0x14, ((index * 2) << 4) | g, (r << 4) | b, enabled_mask(profile))


def profile_commands(profile):
    """Commands that write a whole profile, in the order the official tool uses."""
    cmds = [button_cmd(i, f) for i, f in enumerate(profile.buttons)]
    cmds.append(wheel_cmd(profile.wheel))
    cmds.append(lighting_cmd(profile.lighting))
    for i in range(6):
        cmds.append(dpi_cmd(profile, i))
        cmds.append(color_cmd(profile, i))
    cmds.append(fire_cmd(profile.fire_ms))
    return cmds


def keys_cmd(usages):
    return report(0x15, *list(usages)[:6])


def keys_end_cmds():
    return [report(0x15), report(0x16, 0x00, 0xFF)]


def consumer_cmd(usage):
    return report(0x17, (usage >> 8) & 0xFF, usage & 0xFF)


def parse_button_event(data):
    """Return (button_index, pressed) for a vendor button report, else None."""
    if len(data) >= 3 and data[0] == BUTTON_EVENT_REPORT and data[1] & 0xF0 == 0xF0:
        bid = data[1] & 0x0F
        if bid in BUTTON_IDS:
            return BUTTON_IDS.index(bid), not data[2] & 0x80
    return None
