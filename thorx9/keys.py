"""Keyboard tables: HID usage ids, labels, and Linux evdev key codes."""

USAGE = {}
for i, ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    USAGE[ch] = 0x04 + i
for i, ch in enumerate("1234567890"):
    USAGE[ch] = 0x1E + i
for i in range(12):
    USAGE["F%d" % (i + 1)] = 0x3A + i
USAGE.update({
    "Enter": 0x28, "Esc": 0x29, "Backspace": 0x2A, "Tab": 0x2B, "Space": 0x2C, "-": 0x2D, "=": 0x2E,
    "[": 0x2F, "]": 0x30, "\\": 0x31, ";": 0x33, "'": 0x34, "`": 0x35, ",": 0x36, ".": 0x37, "/": 0x38,
    "CapsLock": 0x39, "PrtSc": 0x46, "ScrollLock": 0x47, "Pause": 0x48, "Insert": 0x49, "Home": 0x4A,
    "PgUp": 0x4B, "Delete": 0x4C, "End": 0x4D, "PgDn": 0x4E, "Right": 0x4F, "Left": 0x50, "Down": 0x51,
    "Up": 0x52, "NumLock": 0x53, "Num/": 0x54, "Num*": 0x55, "Num-": 0x56, "Num+": 0x57, "NumEnter": 0x58,
    "Num1": 0x59, "Num2": 0x5A, "Num3": 0x5B, "Num4": 0x5C, "Num5": 0x5D, "Num6": 0x5E, "Num7": 0x5F,
    "Num8": 0x60, "Num9": 0x61, "Num0": 0x62, "Num.": 0x63, "Menu": 0x65,
    "LCtrl": 0xE0, "LShift": 0xE1, "LAlt": 0xE2, "LSuper": 0xE3,
    "RCtrl": 0xE4, "RShift": 0xE5, "RAlt": 0xE6, "RSuper": 0xE7,
})
LABEL = {v: k for k, v in USAGE.items()}

# Linux evdev KEY_* code -> key name (GTK hardware_keycode = evdev code + 8)
EVDEV = {
    1: "Esc", 2: "1", 3: "2", 4: "3", 5: "4", 6: "5", 7: "6", 8: "7", 9: "8", 10: "9", 11: "0",
    12: "-", 13: "=", 14: "Backspace", 15: "Tab", 16: "Q", 17: "W", 18: "E", 19: "R", 20: "T", 21: "Y",
    22: "U", 23: "I", 24: "O", 25: "P", 26: "[", 27: "]", 28: "Enter", 29: "LCtrl", 30: "A", 31: "S",
    32: "D", 33: "F", 34: "G", 35: "H", 36: "J", 37: "K", 38: "L", 39: ";", 40: "'", 41: "`", 42: "LShift",
    43: "\\", 44: "Z", 45: "X", 46: "C", 47: "V", 48: "B", 49: "N", 50: "M", 51: ",", 52: ".", 53: "/",
    54: "RShift", 55: "Num*", 56: "LAlt", 57: "Space", 58: "CapsLock", 59: "F1", 60: "F2", 61: "F3",
    62: "F4", 63: "F5", 64: "F6", 65: "F7", 66: "F8", 67: "F9", 68: "F10", 69: "NumLock", 70: "ScrollLock",
    71: "Num7", 72: "Num8", 73: "Num9", 74: "Num-", 75: "Num4", 76: "Num5", 77: "Num6", 78: "Num+",
    79: "Num1", 80: "Num2", 81: "Num3", 82: "Num0", 83: "Num.", 87: "F11", 88: "F12", 96: "NumEnter",
    97: "RCtrl", 98: "Num/", 99: "PrtSc", 100: "RAlt", 102: "Home", 103: "Up", 104: "PgUp", 105: "Left",
    106: "Right", 107: "End", 108: "Down", 109: "PgDn", 110: "Insert", 111: "Delete", 119: "Pause",
    125: "LSuper", 126: "RSuper", 127: "Menu",
}


def usage_from_evdev(code):
    name = EVDEV.get(code)
    return USAGE.get(name) if name else None


def usage_label(usage):
    return LABEL.get(usage, "0x%02X" % usage)
