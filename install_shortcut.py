#!/usr/bin/env python3
"""
Install desktop shortcut for Flower Clock.

Creates "🌸 FlowerClock.lnk" on the desktop that launches the flower clock
without a console window (using pythonw.exe).

Run once:  python install_shortcut.py
"""

import os
import sys
import subprocess
import shutil


def find_pythonw() -> str:
    """Find pythonw.exe path."""
    # Try same directory as current python
    python_dir = os.path.dirname(sys.executable)
    pythonw = os.path.join(python_dir, "pythonw.exe")
    if os.path.exists(pythonw):
        return pythonw

    # Try PATH via shutil.which (fast)
    found = shutil.which("pythonw.exe")
    if found:
        return found

    # Fallback to python.exe
    return sys.executable


def get_desktop_path() -> str:
    """Get the user's Desktop folder path."""
    import ctypes
    from ctypes import wintypes
    CSIDL_DESKTOP = 0
    buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
    ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_DESKTOP, None, 0, buf)
    return buf.value


def create_shortcut_ps(target_py: str, shortcut_path: str, pythonw: str):
    """Create a .lnk shortcut using PowerShell."""
    ps_script = f'''
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
$Shortcut.TargetPath = "{pythonw}"
$Shortcut.Arguments = '"{target_py}"'
$Shortcut.WorkingDirectory = "{os.path.dirname(target_py)}"
$Shortcut.WindowStyle = 7
$Shortcut.IconLocation = "{pythonw},0"
$Shortcut.Description = "Flower Clock - 24H Blooming Clock"
$Shortcut.Save()
Write-Host "Shortcut created: {shortcut_path}"
'''
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return False
    print(result.stdout.strip())
    return True


def main():
    print("Flower Clock - Desktop Shortcut Installer")
    print("-" * 40)

    # Find target script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    target_py = os.path.join(script_dir, "flower_clock.py")

    if not os.path.exists(target_py):
        print(f"[ERROR] Cannot find flower_clock.py in {script_dir}")
        sys.exit(1)

    # Find pythonw
    pythonw = find_pythonw()
    print(f"pythonw: {pythonw}")
    print(f"Target: {target_py}")

    # Desktop path
    desktop = get_desktop_path()
    print(f"Desktop: {desktop}")

    shortcut_path = os.path.join(desktop, "FlowerClock.lnk")

    # Remove existing shortcut if present
    if os.path.exists(shortcut_path):
        os.remove(shortcut_path)
        print("Removed old shortcut.")

    # Create shortcut
    ok = create_shortcut_ps(target_py, shortcut_path, pythonw)
    if ok:
        print("\n[DONE] Desktop shortcut created! Double-click 'FlowerClock' on your desktop.")
    else:
        print("\n[ERROR] Failed to create shortcut. Try creating it manually.")
        sys.exit(1)


if __name__ == "__main__":
    main()
