# "Remove Bob": deletes what BOB made. Only the names listed here are touched.
import os
import subprocess
import tempfile
from pathlib import Path

import autostart
import paths

# What BOB saves in his data folder, and what build.bat makes
SAVED = ("models", "voice", "voice_replies", "player_profile", "player_profile_edge", "settings.json", "settings.tmp",
         "bob.log", "last_recording.wav", "tasks.json", "tasks.tmp", "lens.html",
         "apps.json", "notes.txt", "prayer.html", "history.json", "greeted.txt")
BUILT = ("dist/BOB/BOB.exe", "dist/BOB/_internal", "build", "env", "BOB.spec")


SETUP = paths.HOME / "Uninstall Bob.exe"  # only there if he came with the setup: then that one removes him


def plan():
    # (files and folders to delete, folders to delete only if left empty, our exe files)
    home, delete, if_empty = paths.HOME, [], []
    if (home / "start_bob.pyw").is_file():  # really BOB's own folder
        delete += [paths.DATA / name for name in SAVED] + [home / name for name in BUILT]
        if_empty += [paths.DATA, home / "dist/BOB", home / "dist"]

    # The note that tells Smooth where he is, unless it is about another Bob
    local = os.environ.get("LOCALAPPDATA")
    if local:
        note = Path(local) / "BOB" / "where.txt"
        if note.is_file() and str(home).lower() in note.read_text(encoding="utf-8", errors="replace").lower():
            delete += [note, note.with_name("phone.txt"), note.with_name("phone-chat.txt")]  # and the paired phones
            if_empty.append(note.parent)
    return delete, if_empty, [home / "dist/BOB/BOB.exe"]


def quoted(path):
    text = str(path)
    for mark in ("'", "\u2018", "\u2019", "\u201a", "\u201b"):  # PowerShell reads all as quotes
        text = text.replace(mark, mark * 2)
    return f"'{text}'"


def script(pid):
    delete, if_empty, programs = plan()
    lines = [
        "$ErrorActionPreference = 'SilentlyContinue'",
        f"Wait-Process -Id {int(pid)} -Timeout 30",
        "Start-Sleep -Seconds 2",
        # the shortcuts, only if they point at this BOB
        "foreach ($link in (Join-Path ([Environment]::GetFolderPath('Desktop')) 'BOB.lnk'), "
        "(Join-Path ([Environment]::GetFolderPath('Programs')) 'Bob.lnk')) {",
        "if (Test-Path -LiteralPath $link) {",
        "  $target = (New-Object -ComObject WScript.Shell).CreateShortcut($link).TargetPath",
        f"  if (@({', '.join(map(quoted, programs))}) -contains $target) "
        "{ Remove-Item -LiteralPath $link -Force }",
        "} }",
    ]
    lines += [f"Remove-Item -LiteralPath {quoted(p)} -Recurse -Force" for p in delete]
    lines += [f"if ((Test-Path -LiteralPath {quoted(p)}) -and -not (Get-ChildItem -LiteralPath "
              f"{quoted(p)} -Force)) {{ Remove-Item -LiteralPath {quoted(p)} -Force }}"
              for p in if_empty]
    lines.append("Remove-Item -LiteralPath $PSCommandPath -Force")
    return "\n".join(lines) + "\n"


def start():
    if SETUP.is_file():
        os.startfile(SETUP)  # asks, closes him and deletes his files
        return
    # Runs after BOB has closed, because Windows cannot delete a running program
    autostart.remove_if_ours([*plan()[2], paths.HOME / "start_bob.pyw"])
    handle, name = tempfile.mkstemp(prefix="remove_bob_", suffix=".ps1")
    with os.fdopen(handle, "w", encoding="utf-8-sig") as file:
        file.write(script(os.getpid()))
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", name],
                     cwd=tempfile.gettempdir(),
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
