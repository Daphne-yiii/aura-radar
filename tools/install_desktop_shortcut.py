"""Create a Windows desktop + Start-Menu shortcut for Aura Radar.

Usage:
    python tools/install_desktop_shortcut.py            # install
    python tools/install_desktop_shortcut.py --uninstall  # remove

Creates two .lnk files pointing at launch.bat (or .command on macOS /
.desktop on Linux) and registers the brand icon. The script is idempotent
and never overwrites an existing shortcut without removing it first.
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAUNCH = ROOT / "launch.bat" if platform.system() == "Windows" else ROOT / "launch.sh"
ICON = ROOT / "static" / "img" / "favicon.ico"
APP_NAME = "Aura Radar.lnk" if platform.system() == "Windows" else "Aura Radar"


# ------------------------------------------------------------ Windows -----
def _find_pythonw() -> Path | None:
    """Locate the console-less pythonw.exe of the interpreter in use."""
    import sys
    exe = Path(sys.executable)
    candidate = exe.with_name("pythonw.exe")
    if candidate.exists():
        return candidate
    for base in (
        Path.home() / "AppData/Local/Python",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Python",
    ):
        if not base.exists():
            continue
        for p in sorted(base.glob("pythoncore-*/pythonw.exe"), reverse=True):
            return p
    return None


def _win_create(target: Path, shortcut_path: Path, icon: Path | None,
                arguments: str = "") -> None:
    """Use PowerShell + WScript.Shell COM to author a real .lnk file."""
    ps_script = f"""
$ws = New-Object -ComObject WScript.Shell
$shortcut = $ws.CreateShortcut('{shortcut_path}')
$shortcut.TargetPath = '{target}'
$shortcut.WorkingDirectory = '{ROOT}'
$shortcut.WindowStyle = 1
$shortcut.Description = 'Aura Radar — Beauty Insights (native desktop window)'
"""
    if arguments:
        ps_script += f"$shortcut.Arguments = '{arguments}'\n"
    if icon and icon.exists():
        ps_script += f"$shortcut.IconLocation = '{icon}'\n"
    ps_script += "$shortcut.Save()\n"
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        check=True,
    )


def _win_remove(shortcut_path: Path) -> bool:
    try:
        shortcut_path.unlink()
        return True
    except FileNotFoundError:
        return False


def _windows_install() -> list[Path]:
    desktop_dir = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    if not desktop_dir.exists():
        desktop_dir = Path.home() / "Desktop"
    desktop_dir.mkdir(parents=True, exist_ok=True)

    start_menu = (
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs"
    )
    start_menu.mkdir(parents=True, exist_ok=True)

    targets = []

    def _install_link(dest_dir: Path) -> None:
        link = dest_dir / APP_NAME
        if link.exists():
            link.unlink()

        # Preferred: console-less pythonw.exe -> double-click opens the
        # native window directly, no black console box ever appears.
        pythonw = _find_pythonw()
        script = ROOT / "desktop_app.py"
        if pythonw and script.exists():
            _win_create(pythonw, link, ICON,
                        arguments=f'"{script}"')
        elif (ROOT / "dist" / "AuraRadar.exe").exists():
            # Standalone build (needs Smart App Control off to run)
            _win_create(ROOT / "dist" / "AuraRadar.exe", link, ICON)
        elif LAUNCH.exists():
            _win_create(LAUNCH, link, ICON)
        else:
            raise FileNotFoundError("no launcher available "
                                    "(desktop_app.py / dist/AuraRadar.exe / launch.bat)")
        targets.append(link)

    _install_link(desktop_dir)
    _install_link(start_menu)
    return targets


def _windows_uninstall() -> list[Path]:
    desktop_dir = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    start_menu = (
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs"
    )
    removed = []
    for d in (desktop_dir, start_menu):
        if not d.exists():
            continue
        link = d / APP_NAME
        if _win_remove(link):
            removed.append(link)
    return removed


# ------------------------------------------------------------- macOS ------
def _mac_install() -> list[Path]:
    desktop_dir = Path.home() / "Desktop"
    apps_dir = Path.home() / "Applications"
    desktop_dir.mkdir(parents=True, exist_ok=True)
    apps_dir.mkdir(parents=True, exist_ok=True)

    # write launcher.sh
    sh = ROOT / "launch.sh"
    sh.write_text(
        "#!/usr/bin/env bash\n"
        f"cd {shutil.quote(str(ROOT))}\n"
        "exec python3 desktop_app.py\n",
        encoding="utf-8",
    )
    os.chmod(sh, 0o755)

    targets = []
    for dest_dir in (desktop_dir, apps_dir):
        link = dest_dir / "Aura Radar.command"
        if link.exists() or link.is_symlink():
            link.unlink()
        try:
            os.symlink(sh, link)
            targets.append(link)
        except OSError:
            shutil.copy2(sh, link)
            os.chmod(link, 0o755)
            targets.append(link)
    return targets


def _mac_uninstall() -> list[Path]:
    removed = []
    for d in (Path.home() / "Desktop", Path.home() / "Applications"):
        link = d / "Aura Radar.command"
        if link.exists() or link.is_symlink():
            link.unlink()
            removed.append(link)
    return removed


# ----------------------------------------------------------- Linux --------
def _linux_install() -> list[Path]:
    desktop_dir = Path.home() / "Desktop"
    apps_dir = Path.home() / ".local" / "share" / "applications"
    desktop_dir.mkdir(parents=True, exist_ok=True)
    apps_dir.mkdir(parents=True, exist_ok=True)

    sh = ROOT / "launch.sh"
    sh.write_text(
        "#!/usr/bin/env bash\n"
        f"cd {shutil.quote(str(ROOT))}\n"
        "exec python3 desktop_app.py\n",
        encoding="utf-8",
    )
    os.chmod(sh, 0o755)

    icon_str = str(ICON) if ICON.exists() else ""
    desktop_entry = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Aura Radar\n"
        "Comment=Beauty & personal care trend intelligence\n"
        f"Exec={sh}\n"
        f"Icon={icon_str}\n"
        "Terminal=false\n"
        "Categories=Office;News;\n"
        "StartupNotify=true\n"
    )
    targets = []
    for dest_dir in (desktop_dir, apps_dir):
        link = dest_dir / "aura-radar.desktop"
        link.write_text(desktop_entry, encoding="utf-8")
        os.chmod(link, 0o755)
        targets.append(link)
    return targets


def _linux_uninstall() -> list[Path]:
    removed = []
    for d in (Path.home() / "Desktop", Path.home() / ".local/share/applications"):
        f = d / "aura-radar.desktop"
        if f.exists():
            f.unlink()
            removed.append(f)
    return removed


# -------------------------------------------------------------- main ------
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()

    plat = platform.system()
    try:
        if plat == "Windows":
            targets = _windows_uninstall() if args.uninstall else _windows_install()
        elif plat == "Darwin":
            targets = _mac_uninstall() if args.uninstall else _mac_install()
        else:
            targets = _linux_uninstall() if args.uninstall else _linux_install()
    except FileNotFoundError as e:
        print(f"[shortcut] {e}", file=sys.stderr)
        return 1

    verb = "removed" if args.uninstall else "installed"
    if not targets:
        print(f"[shortcut] nothing to {verb}")
        return 0
    for t in targets:
        print(f"[shortcut] {verb}: {t}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())