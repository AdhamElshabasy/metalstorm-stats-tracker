# Build standalone Windows executable (MetalstormLiveTracker.exe)
python -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --windowed `
  --name "MetalstormLiveTracker" `
  --icon "metalstorm/assets/app_icon.ico" `
  --add-data "metalstorm/assets;metalstorm/assets" `
  main.py
