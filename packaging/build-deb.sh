#!/bin/sh
# Build dist/thorx9_<version>_all.deb  (needs only dpkg-deb)
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="${THORX9_VERSION:-$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/thorx9/__init__.py")}"
PKG="$ROOT/build/deb/thorx9"
OUT="$ROOT/dist/thorx9_${VERSION}_all.deb"

rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/usr/lib/python3/dist-packages" \
         "$PKG/usr/lib/udev/rules.d" "$PKG/usr/lib/modules-load.d" "$PKG/usr/share/applications" \
         "$PKG/usr/share/icons/hicolor/scalable/apps" "$PKG/usr/share/doc/thorx9" "$PKG/etc/xdg/autostart"

# program
cp -r "$ROOT/thorx9" "$PKG/usr/lib/python3/dist-packages/"
find "$PKG" -name __pycache__ -prune -exec rm -rf {} +
cat > "$PKG/usr/bin/thorx9" <<'EOF'
#!/usr/bin/python3
from thorx9.cli import main
main()
EOF
chmod 755 "$PKG/usr/bin/thorx9"

# system integration
install -m 644 "$ROOT/packaging/70-thorx9.rules" "$PKG/usr/lib/udev/rules.d/70-thorx9.rules"
echo uinput > "$PKG/usr/lib/modules-load.d/thorx9.conf"
install -m 644 "$ROOT/thorx9/ui/assets/thorx9.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/thorx9.svg"
cat > "$PKG/usr/share/applications/thorx9.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Thor X9 Control
GenericName=Gaming mouse settings
Comment=Configure the Fantech X9 Thor gaming mouse
Exec=thorx9 gui
Icon=thorx9
Terminal=false
Categories=Settings;HardwareSettings;
Keywords=mouse;fantech;thor;dpi;rgb;macro;
EOF
cat > "$PKG/etc/xdg/autostart/thorx9-service.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Thor X9 button service
Comment=Media keys, shortcuts and macros for the Fantech X9 Thor
Exec=thorx9 daemon
Icon=thorx9
Terminal=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF
install -m 644 "$ROOT/README.md" "$PKG/usr/share/doc/thorx9/README.md"
{ echo "thorx9 - Linux configuration tool for the Fantech X9 Thor"; echo "Developer: Arun Shrestha";
  echo "Website: https://www.sthaarun.com.np"; echo "Source: https://github.com/ArunShresthaa/Thorx9-Ubuntu"; echo; cat "$ROOT/LICENSE"; } \
    > "$PKG/usr/share/doc/thorx9/copyright"

# package metadata
SIZE="$(du -sk "$PKG" | cut -f1)"
cat > "$PKG/DEBIAN/control" <<EOF
Package: thorx9
Version: $VERSION
Architecture: all
Section: utils
Priority: optional
Maintainer: Arun Shrestha <arunstha547@gmail.com>
Homepage: https://www.sthaarun.com.np
Vcs-Browser: https://github.com/ArunShresthaa/Thorx9-Ubuntu
Vcs-Git: https://github.com/ArunShresthaa/Thorx9-Ubuntu.git
Installed-Size: $SIZE
Depends: python3 (>= 3.8), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, udev
Recommends: kmod
Description: configuration tool for the Fantech X9 Thor gaming mouse
 Configure buttons, media keys, shortcuts, macros, DPI levels and colours,
 RGB lighting, fire speed, pointer precision and wheel speed of the Fantech
 X9 Thor, in a window laid out like the official Windows software, or from
 the command line. Five profiles, English and Japanese.
EOF
echo /etc/xdg/autostart/thorx9-service.desktop > "$PKG/DEBIAN/conffiles"
cat > "$PKG/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
    modprobe uinput 2>/dev/null || true
    if command -v udevadm >/dev/null; then
        udevadm control --reload-rules || true
        udevadm trigger --subsystem-match=hidraw --subsystem-match=misc --action=change || true
    fi
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q /usr/share/icons/hicolor || true
    command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
fi
exit 0
EOF
cat > "$PKG/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = purge ]; then
    command -v udevadm >/dev/null && udevadm control --reload-rules || true
fi
exit 0
EOF
chmod 755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG/usr/lib/python3" "$PKG/usr/lib/udev" "$PKG/usr/lib/modules-load.d" "$PKG/usr/share" "$PKG/etc" -type f -exec chmod 644 {} +

mkdir -p "$ROOT/dist"
dpkg-deb --root-owner-group -Zxz --build "$PKG" "$OUT" >/dev/null
echo "$OUT"
