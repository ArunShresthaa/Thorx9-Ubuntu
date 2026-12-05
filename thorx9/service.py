"""Host side of the mouse: media keys, shortcuts, macros, wheel speed.

The service listens to the mouse's vendor button reports and answers them,
like the official Windows software does while it is running.
"""

import fcntl
import os
import select
import struct
import subprocess
import sys
import threading
import time

from . import device, functions, model, protocol


# ---------------------------------------------------------------------------
# desktop integration

def set_pointer_speed(level):
    """Pointer precision 1..10 -> GNOME pointer speed -1..1."""
    value = -1 + 2 * (max(1, min(10, int(level))) - 1) / 9.0
    try:
        subprocess.run(["gsettings", "set", "org.gnome.desktop.peripherals.mouse", "speed", "%.3f" % value],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        pass


def apply_profile(mouse, profile):
    """Write a profile to the mouse and the desktop."""
    mouse.send(protocol.profile_commands(profile))
    set_pointer_speed(profile.pointer_speed)


class WheelBooster:
    """Virtual wheel (uinput) that adds notches for wheel speeds above 3."""

    EV_SYN, EV_REL, REL_WHEEL = 0, 2, 8

    def __init__(self):
        self.fd = None
        try:
            fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        except OSError:
            return
        try:
            fcntl.ioctl(fd, 0x40045564, self.EV_REL)      # UI_SET_EVBIT
            fcntl.ioctl(fd, 0x40045566, self.REL_WHEEL)   # UI_SET_RELBIT
            os.write(fd, struct.pack("80sHHHHi" + "i" * 256, b"thorx9 wheel", 3, 0x18F8, 0x0F9F, 1, 0, *([0] * 256)))
            fcntl.ioctl(fd, 0x5501)                       # UI_DEV_CREATE
            self.fd = fd
        except OSError:
            os.close(fd)

    def scroll(self, notches):
        if self.fd is not None and notches:
            os.write(self.fd, struct.pack("llHHi", 0, 0, self.EV_REL, self.REL_WHEEL, notches) +
                     struct.pack("llHHi", 0, 0, self.EV_SYN, 0, 0))


# ---------------------------------------------------------------------------
# key output through the mouse

class KeyOutput:
    def __init__(self, mouse):
        self.mouse = mouse

    def press(self, usages):
        self.mouse.send([protocol.keys_cmd(usages)])

    def finish(self):
        self.mouse.send(protocol.keys_end_cmds())

    def chord(self, usages):
        held = []
        for u in usages:
            held.append(u)
            self.press(held)
            time.sleep(0.008)
        while held:
            held.pop()
            self.press(held)
            time.sleep(0.008)
        self.finish()

    def media(self, usage):
        self.mouse.send([protocol.consumer_cmd(usage)])


def play_macro(out, macro, held, stop):
    """Play a macro. ``held`` is set while the button is down, ``stop`` aborts."""
    if not macro.steps:
        return
    down = []
    runs = 0
    try:
        while not stop.is_set():
            for step in macro.steps:
                if step.delay_ms:
                    stop.wait(step.delay_ms / 1000.0)
                if stop.is_set() or (macro.mode == "while-held" and not held.is_set()):
                    return
                if step.down and step.usage not in down and len(down) < 6:
                    down.append(step.usage)
                elif not step.down and step.usage in down:
                    down.remove(step.usage)
                out.press(down)
            runs += 1
            if macro.mode == "while-held":
                if not held.is_set():
                    return
            elif runs >= macro.repeat:
                return
    finally:
        if down:
            out.press([])
        out.finish()


# ---------------------------------------------------------------------------

class ButtonService(threading.Thread):
    """Watches the mouse; performs host-side functions; re-applies on reconnect."""

    def __init__(self, mouse, settings_provider, on_connect=None, log=None):
        super().__init__(name="thorx9-service", daemon=True)
        self.mouse = mouse
        self.settings = settings_provider
        self.on_connect = on_connect
        self.log = log or (lambda msg: print(msg, file=sys.stderr))
        self.out = KeyOutput(mouse)
        self.stop_event = threading.Event()
        self.held = {}
        self.booster = None

    def stop(self):
        self.stop_event.set()

    def handle_button(self, index, pressed):
        settings = self.settings()
        fid = settings.profile.buttons[index]
        if not pressed:
            ev = self.held.pop(index, None)
            if ev:
                ev.clear()
            return
        f = functions.BY_ID.get(fid)
        if f and f.consumer is not None:
            self.out.media(f.consumer)
        elif f and f.combo:
            self.out.chord(f.combo)
        elif functions.is_macro(fid):
            macro = settings.macros.get(functions.macro_name(fid))
            if macro:
                ev = threading.Event()
                ev.set()
                self.held[index] = ev
                threading.Thread(target=play_macro, args=(self.out, macro, ev, self.stop_event), daemon=True).start()

    def handle_wheel(self, notches):
        profile = self.settings().profile
        extra = profile.wheel_speed // 3 - 1
        if profile.wheel != "scroll" or extra <= 0:
            return
        if self.booster is None:
            self.booster = WheelBooster()
            if self.booster.fd is None:
                self.log("wheel speed: no write access to /dev/uinput (see README)")
        self.booster.scroll(notches * extra)

    def run(self):
        while not self.stop_event.is_set():
            nodes = device.find_nodes()
            if device.Mouse.CONTROL_INTERFACE not in nodes:
                self.stop_event.wait(1.0)
                continue
            try:
                control = os.open(nodes[device.Mouse.CONTROL_INTERFACE], os.O_RDONLY | os.O_NONBLOCK)
            except OSError as e:
                self.log("cannot open mouse: %s" % e)
                self.stop_event.wait(3.0)
                continue
            pointer = None
            try:
                pointer = os.open(nodes[device.Mouse.POINTER_INTERFACE], os.O_RDONLY | os.O_NONBLOCK)
            except (OSError, KeyError):
                pass
            if self.on_connect:
                try:
                    self.on_connect()
                except device.DeviceError as e:
                    self.log(str(e))
            try:
                self._loop(control, pointer)
            finally:
                os.close(control)
                if pointer is not None:
                    os.close(pointer)

    def _loop(self, control, pointer):
        fds = [control] + ([pointer] if pointer is not None else [])
        while not self.stop_event.is_set():
            try:
                ready, _, _ = select.select(fds, [], [], 0.5)
            except OSError:
                return
            for fd in ready:
                try:
                    data = os.read(fd, 64)
                except OSError:
                    return  # unplugged
                if not data:
                    return
                try:
                    if fd == control:
                        ev = protocol.parse_button_event(data)
                        if ev:
                            self.handle_button(*ev)
                    elif len(data) >= 7 and data[0] == 0x01 and data[6]:
                        self.handle_wheel(struct.unpack("b", data[6:7])[0])
                except device.DeviceError as e:
                    self.log(str(e))


class ServiceLock:
    """Makes sure only one thorx9 process (window or daemon) runs the service."""

    def __init__(self):
        os.makedirs(model.CONFIG_DIR, exist_ok=True)
        self.file = open(os.path.join(model.CONFIG_DIR, "service.lock"), "w")
        try:
            fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.owned = True
        except OSError:
            self.owned = False

    def release(self):
        self.file.close()
        self.owned = False


def service_running():
    """True if some thorx9 process (normally the background daemon) is serving the buttons."""
    lock = ServiceLock()
    if lock.owned:
        lock.release()
        return False
    return True


def start_daemon():
    """Start `thorx9 daemon` in the background, detached from the calling process."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ)
    env["PYTHONPATH"] = root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    os.makedirs(model.CONFIG_DIR, exist_ok=True)
    with open(os.path.join(model.CONFIG_DIR, "service.log"), "w") as log:
        return subprocess.Popen([sys.executable, "-m", "thorx9", "daemon"], env=env, cwd="/",
                                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)


class SettingsWatcher:
    """Reloads the config file when it changes (used by the daemon)."""

    def __init__(self, path=None):
        self.path = path or model.CONFIG_FILE
        self.mtime = None
        self.value = model.load(self.path)

    def __call__(self):
        try:
            m = os.path.getmtime(self.path)
        except OSError:
            m = None
        if m != self.mtime:
            self.mtime = m
            self.value = model.load(self.path)
        return self.value


def run_daemon():
    lock = ServiceLock()
    while not lock.owned:
        time.sleep(2)  # another thorx9 process is serving; take over when it exits
        lock = ServiceLock()
    mouse = device.Mouse()
    settings = SettingsWatcher()

    def connected():
        s = settings()
        apply_profile(mouse, s.profile)
        print("thorx9: mouse connected, profile %d applied" % (s.current + 1), flush=True)

    svc = ButtonService(mouse, settings, on_connect=connected)
    svc.start()
    try:
        while svc.is_alive():
            svc.join(1.0)
    except KeyboardInterrupt:
        svc.stop()
