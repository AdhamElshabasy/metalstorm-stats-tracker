# Build standalone versioned Windows executable (e.g., MetalstormLiveTracker_v1.2.0.exe)
$version = (python -c "from metalstorm import __version__; print(__version__)").Trim()
if (-not $version) {
    Write-Error "Could not read __version__ from metalstorm package."
    exit 1
}

$exeName = "MetalstormLiveTracker_v$version"
Write-Host "Building dist\$exeName.exe ..." -ForegroundColor Cyan

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --windowed `
  --name $exeName `
  --icon "metalstorm/assets/app_icon.ico" `
  --add-data "metalstorm/assets;metalstorm/assets" `
  main.py
