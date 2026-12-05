"""The expected bytes below were captured from the official Windows software
(Thor_X9_Software V1.0) talking to a real X9 Thor."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thorx9 import functions, model, protocol  # noqa: E402

OFFICIAL_CFG1 = """
07 10 01 01 00 00 00 00
07 10 02 02 00 00 00 00
07 10 03 03 00 00 00 00
07 10 05 05 00 00 00 00
07 10 04 04 00 00 00 00
07 10 08 0b 00 00 00 00
07 10 06 0c 00 00 00 00
07 11 00 00 00 00 00 00
07 13 7f 92 00 00 00 00
07 09 41 38 3f 00 00 00
07 14 00 0f 3f 00 00 00
07 09 41 59 3f 00 00 00
07 14 2f f0 3f 00 00 00
07 09 41 6a 3f 00 00 00
07 14 4f 00 3f 00 00 00
07 09 41 9b 3f 00 00 00
07 14 60 ff 3f 00 00 00
07 09 41 dc 3f 00 00 00
07 14 8f 0f 3f 00 00 00
07 09 41 fd 3f 00 00 00
07 14 a0 00 3f 00 00 00
07 12 00 06 00 00 00 00
""".split("\n")


def hexes(cmds):
    return [c.hex(" ") for c in cmds]


class ProfileEncoding(unittest.TestCase):
    def test_factory_cfg1_matches_official_software(self):
        expected = [l for l in OFFICIAL_CFG1 if l]
        self.assertEqual(hexes(protocol.profile_commands(model.factory_profiles()[0])), expected)

    def test_media_profile_buttons_and_wheel(self):
        cmds = hexes(protocol.profile_commands(model.factory_profiles()[3]))
        self.assertEqual(cmds[3:9], ["07 10 05 00 00 00 00 00", "07 10 04 00 00 00 00 00",
                                     "07 10 08 00 00 00 00 00", "07 10 06 00 00 00 00 00",
                                     "07 11 01 00 00 00 00 00", "07 13 7f 93 00 00 00 00"])

    def test_firmware_function_codes(self):
        captured = {"left": 1, "middle": 2, "right": 3, "back": 4, "forward": 5, "dpi-loop": 6,
                    "show-desktop": 7, "double-click": 8, "fire": 9, "disabled": 10, "dpi-up": 11,
                    "dpi-down": 12, "media:mute": 0, "shortcut:copy": 0, "macro:x": 0}
        for fid, code in captured.items():
            self.assertEqual(protocol.button_cmd(3, fid)[3], code, fid)

    def test_fire_interval(self):
        for ms, byte in ((0, 0), (10, 1), (50, 6), (100, 0x0C), (255, 0x1F), (300, 0x25)):
            self.assertEqual(protocol.fire_cmd(ms)[3], byte)

    def test_lighting(self):
        L = model.Lighting
        self.assertEqual(protocol.lighting_cmd(L("cyclic", 4, 0x7F)).hex(" "), "07 13 7f 92 00 00 00 00")
        self.assertEqual(protocol.lighting_byte(L("cyclic", 6, 1)), 0x90)
        self.assertEqual(protocol.lighting_byte(L("cyclic", 1, 1)), 0x95)
        self.assertEqual(protocol.lighting_byte(L("fixed", 6, 1)), 0x80)
        self.assertEqual(protocol.lighting_byte(L("static", 3, 1)), 0x86)
        self.assertEqual(protocol.lighting_byte(L("off", 3, 1)), 0x87)

    def test_dpi_level_and_mask(self):
        p = model.factory_profiles()[0]
        for step, byte in ((0, 0x18), (1, 0x28), (3, 0x48), (11, 0xF8)):
            p.dpi[0].step = step
            self.assertEqual(protocol.dpi_cmd(p, 0)[3], byte)
        p.dpi[2].enabled = False
        self.assertEqual(protocol.dpi_cmd(p, 0)[4], 0x3B)
        p.active_dpi = 2  # disabled level is never made active
        self.assertEqual(protocol.dpi_cmd(p, 0)[2], 0x40)

    def test_host_commands(self):
        self.assertEqual(protocol.consumer_cmd(0x02FF).hex(" "), "07 17 02 ff 00 00 00 00")
        self.assertEqual(protocol.keys_cmd([0xE0, 0x06]).hex(" "), "07 15 e0 06 00 00 00 00")
        self.assertEqual([c.hex(" ") for c in protocol.keys_end_cmds()],
                         ["07 15 00 00 00 00 00 00", "07 16 00 ff 00 00 00 00"])
        self.assertEqual(functions.BY_ID["shortcut:copy"].combo, (0xE0, 0x06))
        self.assertEqual(functions.BY_ID["shortcut:find"].combo, (0xE0, 0x09))

    def test_button_events(self):
        self.assertEqual(protocol.parse_button_event(bytes([0x06, 0xF5, 0x00])), (3, True))
        self.assertEqual(protocol.parse_button_event(bytes([0x06, 0xF4, 0x80])), (4, False))
        self.assertEqual(protocol.parse_button_event(bytes([0x06, 0xF8, 0x01])), (5, True))
        self.assertIsNone(protocol.parse_button_event(bytes([0x02, 0xB5, 0x00])))


class SettingsFile(unittest.TestCase):
    def test_round_trip(self):
        s = model.Settings()
        s.current = 3
        s.language = "ja"
        s.macros["hi"] = model.Macro([model.MacroStep(0x0B, True), model.MacroStep(0x0B, False, 30)], "while-held")
        s.profiles[1].buttons[4] = "macro:hi"
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.json")
            model.save(s, path)
            t = model.load(path)
        self.assertEqual(t.to_dict(), s.to_dict())

    def test_bad_file_gives_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(model.load(path).to_dict(), model.Settings().to_dict())


if __name__ == "__main__":
    unittest.main()
