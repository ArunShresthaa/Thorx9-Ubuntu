"""Profiles, macros and the settings file."""

import json
import os
from dataclasses import asdict, dataclass, field
from typing import Dict, List

CONFIG_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "thorx9")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

DPI_STEPS = [200, 400, 600, 800, 1000, 1200, 1600, 2000, 2400, 3200, 4000, 4800]
LED_MODES = ["fixed", "cyclic", "static", "off"]
CYCLE_COLORS = [(255, 255, 0), (0, 0, 255), (255, 0, 255), (0, 255, 0),
                (255, 0, 0), (0, 255, 255), (255, 255, 255)]
BUTTON_COUNT = 7
PROFILE_NAMES = [("Cfg1", "設定1"), ("Cfg2", "設定2"), ("Cfg3", "設定3"), ("Media", "メディア"), ("Game", "ゲーム")]


@dataclass
class DpiLevel:
    step: int = 4            # index into DPI_STEPS
    enabled: bool = True
    color: List[int] = field(default_factory=lambda: [255, 0, 0])

    @property
    def dpi(self):
        return DPI_STEPS[self.step]


@dataclass
class Lighting:
    mode: str = "cyclic"     # one of LED_MODES
    seconds: int = 4         # 1..6, cycle / breathing period
    cycle_mask: int = 0x7F   # which CYCLE_COLORS take part in "cyclic"


@dataclass
class Profile:
    buttons: List[str] = field(default_factory=lambda: ["left", "middle", "right", "forward", "back", "dpi-up", "dpi-down"])
    wheel: str = "scroll"    # "scroll" or "volume"
    dpi: List[DpiLevel] = field(default_factory=lambda: [DpiLevel() for _ in range(6)])
    active_dpi: int = 0
    lighting: Lighting = field(default_factory=Lighting)
    fire_ms: int = 50        # 0..300
    pointer_speed: int = 5   # 1..10
    wheel_speed: int = 3     # 1..10

    def effective_active_dpi(self):
        if self.dpi[self.active_dpi].enabled:
            return self.active_dpi
        return next((i for i, d in enumerate(self.dpi) if d.enabled), 0)

    def copy(self):
        return Profile.from_dict(self.to_dict())

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        p = Profile()
        p.buttons = [str(b) for b in d.get("buttons", p.buttons)][:BUTTON_COUNT]
        p.buttons += Profile().buttons[len(p.buttons):]
        p.wheel = d.get("wheel", p.wheel) if d.get("wheel") in ("scroll", "volume") else "scroll"
        levels = d.get("dpi") or []
        p.dpi = [DpiLevel(int(l.get("step", 4)) % len(DPI_STEPS), bool(l.get("enabled", True)),
                          [int(c) for c in l.get("color", [255, 0, 0])][:3]) for l in levels[:6]]
        p.dpi += [DpiLevel() for _ in range(6 - len(p.dpi))]
        if not any(l.enabled for l in p.dpi):
            p.dpi[0].enabled = True
        p.active_dpi = max(0, min(5, int(d.get("active_dpi", 0))))
        lt = d.get("lighting") or {}
        p.lighting = Lighting(lt.get("mode", "cyclic") if lt.get("mode") in LED_MODES else "cyclic",
                              max(1, min(6, int(lt.get("seconds", 4)))), int(lt.get("cycle_mask", 0x7F)) & 0x7F)
        p.fire_ms = max(0, min(300, int(d.get("fire_ms", 50))))
        p.pointer_speed = max(1, min(10, int(d.get("pointer_speed", 5))))
        p.wheel_speed = max(1, min(10, int(d.get("wheel_speed", 3))))
        return p


@dataclass
class MacroStep:
    usage: int
    down: bool
    delay_ms: int = 0        # wait before this step


@dataclass
class Macro:
    steps: List[MacroStep] = field(default_factory=list)
    mode: str = "once"       # "once" or "while-held"
    repeat: int = 1          # times to play in "once" mode

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        return Macro([MacroStep(int(s["usage"]), bool(s["down"]), max(0, int(s.get("delay_ms", 0))))
                      for s in d.get("steps", [])],
                     "while-held" if d.get("mode") == "while-held" else "once",
                     max(1, int(d.get("repeat", 1))))

    @property
    def duration_ms(self):
        return sum(s.delay_ms for s in self.steps)


Y, B, M, G, R, C, W = [list(c) for c in CYCLE_COLORS]


def factory_profiles():
    """The five profiles as shipped by the official software."""
    def make(buttons, steps, enabled, colors, active, wheel, mode, seconds, mask):
        return Profile(list(buttons), wheel,
                       [DpiLevel(s, bool(e), list(c)) for s, e, c in zip(steps, enabled, colors)],
                       active, Lighting(mode, seconds, mask))
    return [
        make(["left", "middle", "right", "forward", "back", "dpi-up", "dpi-down"],
             [2, 4, 5, 7, 9, 11], [1] * 6, [Y, B, M, G, R, W], 1, "scroll", "cyclic", 4, 0x7F),
        make(["left", "middle", "right", "shortcut:copy", "shortcut:paste", "shortcut:lock", "shortcut:close-window"],
             [2, 4, 6, 8, 9, 10], [1] * 6, [R, Y, G, B, M, W], 0, "scroll", "cyclic", 6, 0x0F),
        make(["left", "middle", "right", "show-desktop", "double-click", "dpi-loop", "media:calculator"],
             [2, 3, 4, 5, 0, 0], [1, 1, 1, 1, 0, 0], [B, Y, G, R, W, W], 0, "scroll", "fixed", 6, 0x7F),
        make(["left", "middle", "right", "media:previous", "media:next", "media:mute", "media:previous"],
             [2, 3, 5, 6, 8, 9], [1] * 6, [Y, B, M, G, R, W], 0, "volume", "cyclic", 3, 0x7F),
        make(["left", "middle", "right", "forward", "back", "dpi-loop", "fire"],
             [2, 4, 6, 8, 9, 11], [1, 1, 1, 1, 1, 0], [Y, B, M, G, R, W], 0, "scroll", "cyclic", 6, 0x7F),
    ]


@dataclass
class Settings:
    profiles: List[Profile] = field(default_factory=factory_profiles)
    current: int = 0
    macros: Dict[str, Macro] = field(default_factory=dict)
    language: str = "en"

    @property
    def profile(self):
        return self.profiles[self.current]

    def to_dict(self):
        return {"version": 1, "current": self.current, "language": self.language,
                "profiles": [p.to_dict() for p in self.profiles],
                "macros": {n: m.to_dict() for n, m in self.macros.items()}}

    @staticmethod
    def from_dict(d):
        s = Settings()
        profs = d.get("profiles") or []
        for i, pd in enumerate(profs[:5]):
            s.profiles[i] = Profile.from_dict(pd)
        s.current = max(0, min(4, int(d.get("current", 0))))
        s.language = "ja" if d.get("language") == "ja" else "en"
        s.macros = {str(n): Macro.from_dict(m) for n, m in (d.get("macros") or {}).items()}
        return s


def load(path=None):
    path = path or CONFIG_FILE
    try:
        with open(path, encoding="utf-8") as f:
            return Settings.from_dict(json.load(f))
    except (OSError, ValueError, TypeError, KeyError):
        return Settings()


def save(settings, path=None):
    path = path or CONFIG_FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(settings.to_dict(), f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)
