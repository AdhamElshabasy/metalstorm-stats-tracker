# Build standalone versioned Windows executable with embedded Windows PE Version Info
$version = (python -c "from metalstorm import __version__; print(__version__)").Trim()
if (-not $version) {
    Write-Error "Could not read __version__ from metalstorm package."
    exit 1
}

$exeName = "MetalstormLiveTracker_v$version"
$parts = $version.Split('.')
while ($parts.Count -lt 4) { $parts += '0' }
$vTuple = "$($parts[0]), $($parts[1]), $($parts[2]), $($parts[3])"

$versionInfo = @"
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=($vTuple),
    prodvers=($vTuple),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [
          StringStruct('CompanyName', 'Adham Elshabasy'),
          StringStruct('FileDescription', 'Metalstorm Live Hangar & Stats Tracker'),
          StringStruct('FileVersion', '$version'),
          StringStruct('InternalName', 'MetalstormLiveTracker'),
          StringStruct('LegalCopyright', 'Copyright (c) Adham Elshabasy'),
          StringStruct('OriginalFilename', '$exeName.exe'),
          StringStruct('ProductName', 'Metalstorm Live Hangar & Stats Tracker'),
          StringStruct('ProductVersion', '$version'),
        ]
      )
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@

Set-Content -Path "version_info.txt" -Value $versionInfo -Encoding UTF8
Write-Host "Building dist\$exeName.exe (v$version) ..." -ForegroundColor Cyan

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --windowed `
  --name $exeName `
  --icon "metalstorm/assets/app_icon.ico" `
  --version-file "version_info.txt" `
  --add-data "metalstorm/assets;metalstorm/assets" `
  main.py

Remove-Item -Force -ErrorAction SilentlyContinue "version_info.txt"
