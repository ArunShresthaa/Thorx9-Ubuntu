"""Command line interface:  thorx9 [command]"""

import argparse
import json
import os
import shutil
import subprocess
import sys

from . import __github__, __version__, __website__, __author__, device, functions, model, protocol, service

UDEV_RULES = """\
# thorx9: give the logged-in user access to the Fantech X9 Thor
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="18f8", ATTRS{idProduct}=="0fc0|1086", TAG+="uaccess"
# wheel speeds above 3 use a virtual wheel
KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"
"""

SYSTEMD_UNIT = """\
[Unit]
Description=thorx9 button service for the Fantech X9 Thor
After=graphical-session.target

[Service]
ExecStart={python} -m thorx9 daemon
Environment=PYTHONPATH={root}
Restart=on-failure

[Install]
WantedBy=default.target
"""

DESKTOP_ENTRY = """\
[Desktop Entry]
Type=Application
Name=Thor X9 Control
Comment=Configure the Fantech X9 Thor gaming mouse
Exec=env PYTHONPATH={root} {python} -m thorx9
Icon=input-mouse
Categories=Settings;HardwareSettings;
"""


def describe(profile, lang="en"):
    lines = []
    for i, f in enumerate(profile.buttons):
        lines.append("  button %d: %s" % (i + 1, functions.label(f, lang)))
    lines.append("  wheel: %s" % profile.wheel)
    for i, lvl in enumerate(profile.dpi):
        mark = "*" if i == profile.effective_active_dpi() else " "
        lines.append("  %sDPI%d: %5d  %s  rgb%s" % (mark, i + 1, lvl.dpi, "on " if lvl.enabled else "off", tuple(lvl.color)))
    lt = profile.lighting
    lines.append("  lighting: %s, %ds, cycle mask 0x%02x" % (lt.mode, lt.seconds, lt.cycle_mask))
    lines.append("  fire: %d ms   pointer precision: %d   wheel speed: %d" % (profile.fire_ms, profile.pointer_speed, profile.wheel_speed))
    return "\n".join(lines)


def cmd_status(args):
    nodes = device.find_nodes()
    print("mouse:", ", ".join("interface %d = %s" % kv for kv in sorted(nodes.items())) if nodes else "not connected")
    for path in nodes.values():
        if not os.access(path, os.R_OK | os.W_OK):
            print("  warning: no access to %s (run: thorx9 install-udev)" % path)
    s = model.load()
    print("config: %s" % model.CONFIG_FILE)
    print("button service:", "running" if service.service_running() else "not running (start it with: thorx9 daemon)")
    print("profile %d (%s):" % (s.current + 1, model.PROFILE_NAMES[s.current][0]))
    print(describe(s.profile))
    print("macros: %s" % (", ".join(sorted(s.macros)) or "none"))


def cmd_apply(args):
    s = model.load()
    if args.profile:
        s.current = args.profile - 1
        model.save(s)
    service.apply_profile(device.Mouse(), s.profile)
    print("profile %d applied" % (s.current + 1))


def cmd_dump(args):
    s = model.load()
    for r in protocol.profile_commands(s.profiles[(args.profile or s.current + 1) - 1]):
        print(r.hex(" "))


def cmd_export(args):
    s = model.load()
    with open(args.file, "w", encoding="utf-8") as f:
        json.dump(s.to_dict(), f, indent=1, ensure_ascii=False)
    print("written", args.file)


def cmd_import(args):
    with open(args.file, encoding="utf-8") as f:
        s = model.Settings.from_dict(json.load(f))
    model.save(s)
    print("imported", args.file)


def cmd_reset(args):
    s = model.load()
    idx = (args.profile or s.current + 1) - 1
    s.profiles[idx] = model.factory_profiles()[idx]
    model.save(s)
    print("profile %d reset to factory defaults" % (idx + 1))


def cmd_daemon(args):
    service.run_daemon()


def cmd_gui(args):
    from .ui.app import main
    main()


def cmd_import_skin(args):
    from . import skinfiles
    path = args.path
    if path is None:
        path = next((p for p in skinfiles.wine_installs() if os.path.isdir(p)), None)
        if path is None:
            raise SystemExit("official software not found in ~/.wine or ~/.wine-fantech; give its folder")
    print("skin copied to", skinfiles.import_skin(path))
    print("the window now uses the official look; `thorx9 remove-skin` switches back")


def cmd_remove_skin(args):
    from . import skinfiles
    if skinfiles.remove_skin():
        print("official skin removed; the window uses thorx9's own look")
    else:
        print("no imported skin")


def cmd_install_udev(args):
    tmp = os.path.join(model.CONFIG_DIR, "70-thorx9.rules")
    os.makedirs(model.CONFIG_DIR, exist_ok=True)
    with open(tmp, "w") as f:
        f.write(UDEV_RULES)
    cmd = "sudo install -m 644 %s /etc/udev/rules.d/70-thorx9.rules && sudo udevadm control --reload && " \
          "sudo modprobe uinput && sudo udevadm trigger" % tmp
    print("Run this (needs your password), then replug the mouse:\n\n  " + cmd + "\n")


def cmd_install(args):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    py = sys.executable
    apps = os.path.expanduser("~/.local/share/applications")
    os.makedirs(apps, exist_ok=True)
    with open(os.path.join(apps, "thorx9.desktop"), "w") as f:
        f.write(DESKTOP_ENTRY.format(root=root, python=py))
    print("menu entry: %s/thorx9.desktop" % apps)
    if args.service:
        units = os.path.expanduser("~/.config/systemd/user")
        os.makedirs(units, exist_ok=True)
        with open(os.path.join(units, "thorx9.service"), "w") as f:
            f.write(SYSTEMD_UNIT.format(root=root, python=py))
        if shutil.which("systemctl"):
            subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
            subprocess.run(["systemctl", "--user", "enable", "--now", "thorx9.service"], check=False)
        print("background service: systemctl --user status thorx9")


def build_parser():
    p = argparse.ArgumentParser(prog="thorx9", description="Configure the Fantech X9 Thor gaming mouse.")
    p.add_argument("--version", action="version", version="thorx9 %s by %s (%s, %s)" % (__version__, __author__, __website__.split("//")[1], __github__.split("//")[1]))
    sub = p.add_subparsers(dest="command")
    sub.add_parser("gui", help="open the configuration window (default)").set_defaults(func=cmd_gui)
    sub.add_parser("status", help="show the mouse and the current profile").set_defaults(func=cmd_status)
    a = sub.add_parser("apply", help="write the current (or given) profile to the mouse")
    a.add_argument("profile", nargs="?", type=int, choices=range(1, 6))
    a.set_defaults(func=cmd_apply)
    d = sub.add_parser("dump", help="print the HID reports of a profile")
    d.add_argument("profile", nargs="?", type=int, choices=range(1, 6))
    d.set_defaults(func=cmd_dump)
    r = sub.add_parser("reset", help="restore a profile's factory defaults")
    r.add_argument("profile", nargs="?", type=int, choices=range(1, 6))
    r.set_defaults(func=cmd_reset)
    e = sub.add_parser("export", help="save all profiles and macros to a file")
    e.add_argument("file")
    e.set_defaults(func=cmd_export)
    i = sub.add_parser("import", help="load profiles and macros from a file")
    i.add_argument("file")
    i.set_defaults(func=cmd_import)
    sub.add_parser("daemon", help="run the button service (media keys, shortcuts, macros)").set_defaults(func=cmd_daemon)
    s = sub.add_parser("import-skin", help="copy the official software's skin for the original look")
    s.add_argument("path", nargs="?", help="folder of the official software or its 'skins' folder "
                                           "(default: look for a Wine install)")
    s.set_defaults(func=cmd_import_skin)
    sub.add_parser("remove-skin", help="go back to thorx9's own look").set_defaults(func=cmd_remove_skin)
    sub.add_parser("install-udev", help="print the command that grants access to the mouse").set_defaults(func=cmd_install_udev)
    inst = sub.add_parser("install", help="add a menu entry (and optionally the background service)")
    inst.add_argument("--service", action="store_true", help="also enable the systemd user service")
    inst.set_defaults(func=cmd_install)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    func = getattr(args, "func", cmd_gui)
    try:
        func(args)
    except device.DeviceError as e:
        sys.exit("thorx9: %s" % e)
