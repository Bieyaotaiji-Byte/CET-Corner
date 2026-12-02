[CmdletBinding()]
param([string]$Python)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if ($env:OS -ne 'Windows_NT') {
    throw 'Build the Windows executable on Windows.'
}
if ($Python) {
    $interpreter = (Get-Command $Python -CommandType Application -ErrorAction Stop).Source
} else {
    $interpreter = Join-Path $projectRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $interpreter -PathType Leaf)) {
        $interpreter = (Get-Command python -CommandType Application -ErrorAction Stop).Source
    }
}

Push-Location -LiteralPath $projectRoot
try {
    $null = New-Item -ItemType Directory -Path 'build' -Force
    $drawIcon = @'
from PySide6.QtWidgets import QApplication
from src.tray import make_icon
app = QApplication(["CET-Corner", "-platform", "offscreen"])
if not make_icon().pixmap(64, 64).save("build/corner.ico", "ICO"):
    raise SystemExit("Could not generate the application icon")
'@
    $drawIcon | & $interpreter -
    if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed.' }

    # The default QtGui hook includes optional plugins that pull Qt Quick,
    # QML and PDF back in as native DLLs even when their bindings are excluded.
    $hookDir = Join-Path $projectRoot 'build\hooks'
    $null = New-Item -ItemType Directory -Path $hookDir -Force
    $guiHook = @'
from pathlib import Path
from PyInstaller.utils.hooks.qt import add_qt6_dependencies

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
unused_plugins = {"qtvirtualkeyboardplugin.dll", "qpdf.dll"}
binaries = [(source, dest) for source, dest in binaries
            if Path(source).name.casefold() not in unused_plugins]
'@
    [IO.File]::WriteAllText((Join-Path $hookDir 'hook-PySide6.QtGui.py'), $guiHook)
    $iconPath = Join-Path $projectRoot 'build\corner.ico'
    $corpusPath = Join-Path $projectRoot 'data\sentences.json'
    $mascotPath = Join-Path $projectRoot 'assets\mascots'
    $options = @(
        '--noconfirm', '--onefile', '--windowed', '--noupx',
        '--name', 'CET-Corner',
        '--specpath', 'build',
        '--additional-hooks-dir', $hookDir,
        '--icon', $iconPath,
        '--add-data', ($corpusPath + ':data'),
        '--add-data', ($mascotPath + ':assets/mascots')
    )
    $excluded = @(
        'QtWebEngineCore', 'QtWebEngineWidgets', 'QtWebEngineQuick',
        'QtMultimedia', 'QtMultimediaWidgets', 'Qt3DCore', 'Qt3DRender',
        'QtQuick', 'QtQml', 'QtQuickWidgets', 'QtQuickControls2',
        'QtOpenGLWidgets', 'QtPdf', 'QtPdfWidgets', 'QtDesigner'
    )
    foreach ($module in $excluded) { $options += @('--exclude-module', "PySide6.$module") }
    & $interpreter -m PyInstaller @options 'main.py'
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    $result = Get-Item -LiteralPath 'dist/CET-Corner.exe' -ErrorAction Stop
    Write-Output ('Built {0} ({1:N1} MiB)' -f $result.FullName, ($result.Length / 1MB))
} finally {
    Pop-Location
}
