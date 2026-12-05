"""Finding the mouse and talking to it through Linux hidraw."""

import fcntl
import glob
import os
import threading

VENDOR_ID = 0x18F8
PRODUCT_IDS = (0x1086, 0x0FC0)


class DeviceError(Exception):
    pass


class NotFound(DeviceError):
    def __init__(self):
        super().__init__("Fantech X9 Thor not found")


class AccessDenied(DeviceError):
    def __init__(self, path):
        super().__init__("no permission to open %s - install the udev rule (see README)" % path)
        self.path = path


def _hidiocsfeature(size):
    return (3 << 30) | (size << 16) | (ord("H") << 8) | 0x06


def _hidiocgfeature(size):
    return (3 << 30) | (size << 16) | (ord("H") << 8) | 0x07


def find_nodes(sysfs="/sys/class/hidraw"):
    """Map USB interface number -> /dev/hidrawN for every connected X9 Thor interface."""
    nodes = {}
    for node in sorted(glob.glob(os.path.join(sysfs, "hidraw*"))):
        try:
            with open(os.path.join(node, "device", "uevent")) as f:
                fields = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
            _, vid, pid = fields.get("HID_ID", "::").split(":")
            if int(vid, 16) != VENDOR_ID or int(pid, 16) not in PRODUCT_IDS:
                continue
            usb_interface = os.path.basename(os.path.dirname(os.path.realpath(os.path.join(node, "device"))))
            nodes[int(usb_interface.rsplit(".", 1)[1])] = "/dev/" + os.path.basename(node)
        except (OSError, ValueError, IndexError):
            continue
    return nodes


class Mouse:
    """Control channel of the mouse (feature reports on interface 1)."""

    CONTROL_INTERFACE = 1
    POINTER_INTERFACE = 0

    def __init__(self):
        self._lock = threading.Lock()

    @classmethod
    def control_node(cls):
        return find_nodes().get(cls.CONTROL_INTERFACE)

    def connected(self):
        return self.control_node() is not None

    def _open(self):
        path = self.control_node()
        if not path:
            raise NotFound()
        try:
            return os.open(path, os.O_RDWR)
        except PermissionError:
            raise AccessDenied(path) from None
        except OSError:
            raise NotFound() from None

    def send(self, reports):
        with self._lock:
            fd = self._open()
            try:
                for r in reports:
                    buf = bytearray(r)
                    fcntl.ioctl(fd, _hidiocsfeature(len(buf)), buf)
            except OSError as e:
                raise DeviceError("write failed: %s" % e) from None
            finally:
                os.close(fd)

    def read_feature(self, report_id=7, size=8):
        with self._lock:
            fd = self._open()
            try:
                buf = bytearray(size)
                buf[0] = report_id
                fcntl.ioctl(fd, _hidiocgfeature(size), buf)
                return bytes(buf)
            finally:
                os.close(fd)
