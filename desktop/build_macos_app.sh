#!/usr/bin/env bash
# Builds LabelLex.app and installs it into ~/Applications.
#
# The bundle runs the code in this checkout with the repo's .venv, so it
# shares the same database and uploads as the dev servers. Re-run after
# frontend changes (it rebuilds frontend/dist) or after the venv's Python
# is upgraded (the stub links against its libpython).
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
DESKTOP="$REPO/desktop"
BUILD="$DESKTOP/build"
APP="$BUILD/LabelLex.app"
INSTALL_DIR="${LABELLEX_INSTALL_DIR:-$HOME/Applications}"
VENV_PY="$REPO/.venv/bin/python"

[ -x "$VENV_PY" ] || { echo "missing $VENV_PY — create the venv first" >&2; exit 1; }

echo "==> Checking Python deps"
"$VENV_PY" -c "import webview, uvicorn, pymupdf" 2>/dev/null || {
  echo "pywebview missing — install with: uv pip install --python .venv/bin/python pywebview" >&2
  exit 1
}

echo "==> Building frontend"
(cd "$REPO/frontend" && npm run build >/dev/null)

echo "==> Rendering icon"
rm -rf "$BUILD"
mkdir -p "$BUILD/LabelLex.iconset"
"$VENV_PY" -W ignore - "$DESKTOP/icon.svg" "$BUILD" <<'PY'
import sys
from pathlib import Path

import pymupdf

svg, out = sys.argv[1], Path(sys.argv[2])
page = pymupdf.open(svg)[0]
page.get_pixmap(alpha=True).save(out / "icon_1024.png")
for size in (16, 32, 128, 256, 512):
    for scale in (1, 2):
        px = size * scale
        pix = page.get_pixmap(matrix=pymupdf.Matrix(px / 1024, px / 1024), alpha=True)
        suffix = "" if scale == 1 else "@2x"
        pix.save(out / "LabelLex.iconset" / f"icon_{size}x{size}{suffix}.png")
PY
iconutil -c icns "$BUILD/LabelLex.iconset" -o "$BUILD/LabelLex.icns"

echo "==> Compiling bundle executable"
PY_HOME="$(sed -n 's/^home = //p' "$REPO/.venv/pyvenv.cfg")/.."
PY_HOME="$(cd "$PY_HOME" && pwd)"
PY_VER="$("$VENV_PY" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
clang -O2 -o "$APP/Contents/MacOS/LabelLex" "$DESKTOP/macos/stub.c" \
  -I"$PY_HOME/include/python$PY_VER" \
  -L"$PY_HOME/lib" -lpython"$PY_VER" \
  -DLABELLEX_VENV_PYTHON="\"$VENV_PY\"" \
  -DLABELLEX_LAUNCHER="\"$DESKTOP/launcher.py\""
# uv's libpython has an absolute, patch-versioned install name; point at the
# stable minor-version symlink so a patch upgrade doesn't break the app.
OLD_NAME="$(otool -D "$PY_HOME/lib/libpython$PY_VER.dylib" | tail -1)"
install_name_tool -change "$OLD_NAME" "$PY_HOME/lib/libpython$PY_VER.dylib" \
  "$APP/Contents/MacOS/LabelLex" 2>/dev/null || true

cp "$BUILD/LabelLex.icns" "$APP/Contents/Resources/LabelLex.icns"
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>LabelLex</string>
  <key>CFBundleDisplayName</key><string>LabelLex</string>
  <key>CFBundleIdentifier</key><string>local.labellex.desktop</string>
  <key>CFBundleVersion</key><string>0.0.1</string>
  <key>CFBundleShortVersionString</key><string>0.0.1</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>LabelLex</string>
  <key>CFBundleIconFile</key><string>LabelLex</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>LSApplicationCategoryType</key><string>public.app-category.productivity</string>
</dict>
</plist>
PLIST
codesign --force --sign - "$APP" >/dev/null 2>&1 || true

echo "==> Installing to $INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
rm -rf "$INSTALL_DIR/LabelLex.app"
cp -R "$APP" "$INSTALL_DIR/"
touch "$INSTALL_DIR/LabelLex.app"
echo "Done: open \"$INSTALL_DIR/LabelLex.app\""
