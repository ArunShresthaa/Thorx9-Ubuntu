# thorx9

A Linux configuration tool for the **Fantech X9 Thor** gaming mouse (USB `18f8:0fc0` and `18f8:1086`).
It has every feature of the official Windows software, in a window with the same layout, plus a command line.

<p align="center">
  <img src="docs/screenshots/base.png" width="720" alt="Base Setting: button functions, wheel and DPI levels">
</p>
<p align="center">
  <img src="docs/screenshots/advanced.png" width="356" alt="Advanced Setting: pointer, wheel and fire speed, macro editor">
  <img src="docs/screenshots/lighting.png" width="356" alt="LED Setting: lighting mode, speed, colours and live preview">
</p>

| Official feature | thorx9 |
|---|---|
| 7 programmable buttons: mouse buttons, Back/Forward, DPI Loop/+/-, Show Desktop, Double click, Fire, off | ✔ (run by the mouse) |
| Media keys (Browser, Player, Mail, Vol±, Previous/Next, Mute, Play/Pause, Calculator) | ✔ (run by thorx9) |
| Shortcuts (Copy, Paste, Select All, Undo, Find, Close Window, My Computer, Lock PC) | ✔ (run by thorx9) |
| Macros: record, edit delays, Run till Release, Repeat × N, import/export | ✔ (run by thorx9) |
| Wheel as scroll or volume | ✔ |
| 6 DPI levels 200–4800, on/off, active level, colour | ✔ |
| LED: Fixed (breathing) / Cyclic / Static / OFF, 1–6 s, 7-colour cycle selection | ✔ |
| Fire (auto-click) speed 0–300 ms | ✔ |
| Pointer precision, wheel speed | ✔ (desktop / virtual wheel) |
| Five profiles (Cfg1–3, Media, Game) with factory defaults, Import/Export Cfg, Reset | ✔ |
| English / 日本語 | ✔ |

## Install on Ubuntu / Debian (recommended)

**[Download the latest installer](https://github.com/ArunShresthaa/Thorx9-Ubuntu/releases/latest/download/thorx9_latest_all.deb)**
(every version is on the [Releases page](https://github.com/ArunShresthaa/Thorx9-Ubuntu/releases)). Double-click the file (it opens in App Center), or run:

```
sudo apt install ./thorx9_latest_all.deb
```

Then open **Thor X9 Control** from the app menu. The package sets up everything: access to the mouse for the
logged-in user (no groups needed), the virtual-wheel module, a menu entry, and a background service that starts at
login so media keys, shortcuts and macros work with the window closed (opening the window also starts it). Remove it with `sudo apt remove thorx9`.

Every push to `main` is tested and built by GitHub Actions. A new release is published when `__version__` in
`thorx9/__init__.py` changes, so to release, raise the version and push.
To build the package yourself: `packaging/build-deb.sh` (writes `dist/thorx9_<version>_all.deb`; needs only `dpkg-deb`).

## Run from source

### Requirements

Python 3.8+ and GTK 3 bindings from your distribution. No pip packages are needed.

```
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0     # Debian / Ubuntu
sudo pacman -S python-gobject python-cairo gtk3                 # Arch
sudo dnf install python3-gobject python3-cairo gtk3             # Fedora
```

## Quick start

```
bin/thorx9 install-udev      # prints a sudo command that gives you access to the mouse; run it, replug the mouse
bin/thorx9                   # open the window
```

`bin/thorx9` runs from the source folder. To install it as a command instead: `pip install --user .`
(then `thorx9 …`). `bin/thorx9 install` adds a menu entry.

## Command line

```
thorx9                    open the window (same as: thorx9 gui)
thorx9 status             mouse connection and the current profile
thorx9 apply [1-5]        write the current (or given) profile to the mouse
thorx9 reset [1-5]        restore a profile's factory defaults
thorx9 export FILE        save all profiles and macros;  thorx9 import FILE to load them
thorx9 dump [1-5]         print the HID reports a profile produces
thorx9 daemon             run the button service in the foreground
thorx9 install --service  menu entry + systemd user service (starts at login)
thorx9 import-skin [DIR]  use the official software's look (see below); remove-skin undoes it
```

## Media keys, shortcuts and macros

The mouse can only run the basic functions itself. For the others it reports the button press, and the computer
answers by asking the mouse to send the key (that is also how the official software works). A small background
service, `thorx9 daemon`, does this. It starts at login, and opening the window also starts it if it is not running,
so these buttons keep working after you close the window. `thorx9 status` shows whether it runs; its log is
`~/.config/thorx9/service.log`. Only one thorx9 process serves the buttons at a time.

## Look

thorx9 has its own dark design with a red accent, laid out like the official software so everything is where Fantech
users expect it. All artwork, including the app icon, is original and MIT licensed.

If you have the official software's skin on your computer, thorx9 can use it instead to look exactly like the Windows
app. thorx9 never ships Fantech artwork; the skin stays on your machine:

* `thorx9 import-skin "<folder of the official software>"` copies it to `~/.config/thorx9/skin`. Without a folder it
  looks for the official software installed with Wine (`~/.wine` or `~/.wine-fantech`).
* `thorx9 remove-skin` goes back to thorx9's own design.
* `THORX9_SKIN_DIR` points at a skin folder for one run; `THORX9_NO_SKIN=1` ignores any skin.

## Notes

* Pointer precision sets GNOME's mouse speed (`org.gnome.desktop.peripherals.mouse speed`).
* Wheel speed above 3 adds scroll steps through a virtual wheel. That needs `/dev/uinput` access, which the udev rule
  from `install-udev` grants (the `uinput` module must be loaded). Speeds below 3 behave like 3.
* Settings live in `~/.config/thorx9/config.json`.

## Protocol

See `thorx9/protocol.py`. All commands are 8-byte HID feature reports (id 7) on interface 1. `tests/` checks the
encoder against traffic captured from the official software.

## Development

```
python3 -m unittest discover -s tests
python3 tools/screenshots.py      # regenerate docs/screenshots after UI changes
```

## Developer

**Arun Shrestha**, [arunstha547@gmail.com](mailto:arunstha547@gmail.com), [www.sthaarun.com.np](https://www.sthaarun.com.np), GitHub [ArunShresthaa/Thorx9-Ubuntu](https://github.com/ArunShresthaa/Thorx9-Ubuntu)

## License

MIT, see [LICENSE](LICENSE).
