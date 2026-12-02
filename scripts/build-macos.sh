#!/bin/bash
# Build on macOS with an arm64 Python environment; no dependencies are installed.
set -euo pipefail

usage() {
    cat <<'EOF'
Usage: [CET_BUILD_PYTHON=/path/to/venv/bin/python] [CET_BUILD_DIR=/path/to/output] bash scripts/build-macos.sh

Defaults: ../work/qa-env/bin/python and ../work/macos-arm64, relative to the
project root. The output directory must not contain a previous build's files.
EOF
}

if [ "$#" -gt 0 ]; then
    if [ "$#" -eq 1 ] && { [ "$1" = "--help" ] || [ "$1" = "-h" ]; }; then
        usage
        exit 0
    fi
    usage >&2
    exit 2
fi

project_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
workspace_root=$(CDPATH= cd -- "$project_root/.." && pwd -P)
python=${CET_BUILD_PYTHON:-"$workspace_root/work/qa-env/bin/python"}
output=${CET_BUILD_DIR:-"$workspace_root/work/macos-arm64"}

if [ "$(uname -s)" != "Darwin" ]; then
    echo 'Error: build this app on macOS.' >&2
    exit 1
fi
if [ ! -x "$python" ]; then
    echo "Error: Python is not executable: $python" >&2
    exit 1
fi
python_dir=$(CDPATH= cd -- "$(dirname -- "$python")" && pwd -P)
python="$python_dir/$(basename -- "$python")"
case "$project_root" in
    *:*) echo 'Error: project path cannot contain a colon (PyInstaller --add-data separator).' >&2; exit 1 ;;
esac
if [ ! -f "$project_root/data/sentences.json" ] || [ ! -d "$project_root/assets/mascots" ]; then
    echo 'Error: built-in sentence data or mascot directory is missing.' >&2
    exit 1
fi

# Inspect package metadata only; do not import Qt or create a QApplication.
PYTHONDONTWRITEBYTECODE=1 "$python" -I -B - <<'PY'
import importlib.metadata as metadata
import platform
import sys

if sys.platform != "darwin" or platform.machine() != "arm64":
    raise SystemExit("Error: the selected Python must run natively as macOS arm64.")
if sys.prefix == sys.base_prefix:
    raise SystemExit("Error: select a virtual environment containing PyInstaller and PySide6.")
print("Python:", sys.version.split()[0], "architecture:", platform.machine())
for package in ("PyInstaller", "PySide6"):
    try:
        print(f"{package}: {metadata.version(package)}")
    except metadata.PackageNotFoundError:
        raise SystemExit(f"Error: {package} is not installed in the selected environment.")
PY

# Refuse to overwrite an earlier build, including partially completed builds.
for path in "$output/dist" "$output/build" "$output/spec" "$output/pyinstaller-cache" "$output/tmp"; do
    if [ -e "$path" ] || [ -L "$path" ]; then
        echo "Error: output already exists: $path; choose a fresh CET_BUILD_DIR." >&2
        exit 1
    fi
done
mkdir -p -- "$output/dist" "$output/build" "$output/spec" "$output/pyinstaller-cache" "$output/tmp"
output=$(CDPATH= cd -- "$output" && pwd -P)
export PYINSTALLER_CONFIG_DIR="$output/pyinstaller-cache"
export TMPDIR="$output/tmp/"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0
unset PYTHONPATH PYTHONHOME

cd -- "$project_root"
options=(
    --noconfirm --onedir --windowed --noupx
    --name CET-Corner
    --target-architecture arm64
    --osx-bundle-identifier org.cetcorner.app
    --distpath "$output/dist" --workpath "$output/build" --specpath "$output/spec"
    --add-data "$project_root/data:data"
    --add-data "$project_root/assets/mascots:assets/mascots"
)
excluded=(
    QtWebEngineCore QtWebEngineWidgets QtWebEngineQuick
    QtMultimedia QtMultimediaWidgets Qt3DCore Qt3DRender
    QtQuick QtQml QtQuickWidgets QtQuickControls2
    QtOpenGLWidgets QtPdf QtPdfWidgets QtDesigner
)
for module in "${excluded[@]}"; do
    options+=(--exclude-module "PySide6.$module")
done

"$python" -B -m PyInstaller "${options[@]}" "$project_root/main.py"
if [ ! -d "$output/dist/CET-Corner.app" ]; then
    echo 'Error: PyInstaller did not produce CET-Corner.app.' >&2
    exit 1
fi
if ! codesign --verify --deep --strict "$output/dist/CET-Corner.app"; then
    echo 'Error: the generated app did not pass code-signature verification.' >&2
    exit 1
fi
echo "Built: $output/dist/CET-Corner.app"
