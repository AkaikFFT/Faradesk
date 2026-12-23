$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
python -m pip install -r requirements-native.txt 'pyinstaller>=6.15,<7'
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
$version = ((python desk.py --version) -split ' ')[-1]
$bundle = "dist/FaraDesk-v$version-Windows-x64"
$webPath = (Resolve-Path web).Path
python -m PyInstaller --noconfirm --clean --console --onedir --name FaraDesk --paths . --add-data "${webPath}:web" --hidden-import mss.windows --exclude-module gi --distpath "$bundle/runtime" --workpath 'build/frozen-windows' --specpath 'build' scripts/windows_entry.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
Copy-Item start-windows.bat, LICENSE, docs/quickstart/Windows.md $bundle
New-Item -ItemType Directory -Force "$bundle/docs" | Out-Null
Copy-Item docs/GUIDE.platforms.md "$bundle/docs/"
Rename-Item "$bundle/Windows.md" 'README.md'
python scripts/smoke_portable.py "$bundle/runtime/FaraDesk/FaraDesk.exe"
if ($LASTEXITCODE -ne 0) { throw 'Portable smoke test failed' }
Move-Item "$bundle/runtime/FaraDesk" "$bundle/runtime-temp"
Remove-Item "$bundle/runtime"
Move-Item "$bundle/runtime-temp" "$bundle/runtime"
& (Join-Path (Resolve-Path $bundle).Path "start-windows.bat") --version
if ($LASTEXITCODE -ne 0) { throw 'Launcher failed' }
Compress-Archive -Path $bundle -DestinationPath "$bundle.zip" -Force
python -m zipfile -t "$bundle.zip"
if ($LASTEXITCODE -ne 0) { throw 'Archive integrity check failed' }

# Exercise the exact downloaded ZIP and bundled runtime after extraction.
$checkDir = Join-Path ([System.IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
try {
    Expand-Archive -Path "$bundle.zip" -DestinationPath $checkDir
    $unpacked = Join-Path $checkDir (Split-Path $bundle -Leaf)
    python scripts/smoke_portable.py "$unpacked/runtime/FaraDesk.exe"
    if ($LASTEXITCODE -ne 0) { throw 'Extracted executable smoke test failed' }
    & (Join-Path $unpacked "start-windows.bat") --version
    if ($LASTEXITCODE -ne 0) { throw 'Extracted launcher failed' }
} finally {
    Remove-Item -Recurse -Force $checkDir -ErrorAction SilentlyContinue
}
