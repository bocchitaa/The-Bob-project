# Small things Bob asks of Windows: keys, windows, folders, apps. No talking here.
import json
import os
import re
import subprocess
import time
from difflib import SequenceMatcher
from pathlib import Path

import paths

HOME = Path.home()
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ---- keys ----

KEYS = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "enter": 0x0D, "escape": 0x1B, "tab": 0x09, "space": 0x20,
        "backspace": 0x08, "delete": 0x2E, "home": 0x24, "end": 0x23, "page up": 0x21, "page down": 0x22,
        "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28, "f5": 0x74, "f11": 0x7A, "plus": 0xBB,
        "minus": 0xBD, "next track": 0xB0, "previous track": 0xB1, "win": 0x5B}
EXTENDED = {0x2E, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28, 0xB0, 0xB1, 0x5B}


def press(*names, times=1):
    # press("ctrl", "t"): all down, then all up again
    import ctypes
    codes = [KEYS.get(name) or ord(name.upper()) for name in names]
    for _ in range(times):
        for code in codes:
            ctypes.windll.user32.keybd_event(code, 0, 1 if code in EXTENDED else 0, 0)
        for code in reversed(codes):
            ctypes.windll.user32.keybd_event(code, 0, 2 | (1 if code in EXTENDED else 0), 0)
        if times > 1:
            time.sleep(0.03)


def write(text):
    # Types the text itself, whatever the keyboard layout is
    import ctypes
    from ctypes import wintypes

    class Key(ctypes.Structure):
        _fields_ = [("code", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]

    class Input(ctypes.Structure):
        _fields_ = [("kind", wintypes.DWORD), ("key", Key), ("room", ctypes.c_ubyte * 8)]

    units = text.encode("utf-16-le")
    events = []
    for at in range(0, len(units), 2):
        unit = int.from_bytes(units[at:at + 2], "little")
        events += [Input(1, Key(0, unit, 4, 0, 0)), Input(1, Key(0, unit, 6, 0, 0))]
    user = ctypes.WinDLL("user32")
    user.SendInput.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]
    return user.SendInput(len(events), (Input * len(events))(*events), ctypes.sizeof(Input)) == len(events)


# ---- windows ----

def user32():
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL("user32")
    hwnd = wintypes.HWND
    user.GetForegroundWindow.restype = hwnd
    for name in ("IsZoomed", "IsIconic", "SetForegroundWindow"):
        getattr(user, name).argtypes = [hwnd]
    user.ShowWindow.argtypes = [hwnd, ctypes.c_int]
    user.PostMessageW.argtypes = [hwnd, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.SetWindowPos.argtypes = [hwnd, hwnd] + [ctypes.c_int] * 4 + [wintypes.UINT]
    user.GetWindowLongW.argtypes = [hwnd, ctypes.c_int]
    user.MonitorFromWindow.argtypes = [hwnd, wintypes.DWORD]
    user.MonitorFromWindow.restype = wintypes.HANDLE
    user.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    user.GetWindowRect.argtypes = [hwnd, ctypes.POINTER(wintypes.RECT)]
    return user


def open_windows():
    # (window, title, program path), front to back, without Bob, the bar and the desktop
    import jobs
    ours = os.getpid()
    skip = ("smooth.exe", "textinputhost.exe")
    found = []
    for window, title, pid, program in jobs.windows():
        name = Path(program).name.lower()
        if pid == ours or title == "Program Manager" or name in skip:
            continue
        if hidden(window):
            continue
        found.append((window, title, program))
    return found


def hidden(window):
    # Store apps that are asleep still count as visible; the desktop knows better
    import ctypes
    from ctypes import wintypes
    try:
        state = wintypes.DWORD()
        ctypes.WinDLL("dwmapi").DwmGetWindowAttribute(wintypes.HWND(window), 14, ctypes.byref(state), 4)
        return bool(state.value)
    except OSError:
        return False


def front():
    # The window you are using. If that is Bob's own, the one behind it, which is then brought forward.
    import jobs
    windows = open_windows()
    if not windows:
        return None
    now = user32().GetForegroundWindow()
    for window, title, program in windows:
        if window == now:
            return window
    window = next((w for w, t, p in windows if not user32().IsIconic(w)), None)
    if window:
        jobs.bring_forward(window)
    return window


def work_area(window):
    # The screen this window is on, without the taskbar
    import ctypes
    from ctypes import wintypes

    class Monitor(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("whole", wintypes.RECT), ("work", wintypes.RECT),
                    ("flags", wintypes.DWORD)]
    monitor = Monitor(size=ctypes.sizeof(Monitor))
    user = user32()
    user.GetMonitorInfoW(user.MonitorFromWindow(window, 2), ctypes.byref(monitor))
    return monitor.work.left, monitor.work.top, monitor.work.right, monitor.work.bottom


def place(window, left, top, width, height):
    # Parts of the screen, 0 to 1
    x1, y1, x2, y2 = work_area(window)
    w, h = x2 - x1, y2 - y1
    user = user32()
    user.ShowWindow(window, 9)
    user.SetWindowPos(window, None, x1 + round(w * left), y1 + round(h * top), round(w * width), round(h * height), 0x14)


def shell():
    import comtypes.client
    return comtypes.client.CreateObject("Shell.Application", dynamic=True)


# ---- folders and files ----

SKIP = {"appdata", "node_modules", "__pycache__", "site-packages", "$recycle.bin", "windows", "program files",
        "program files (x86)", "programdata", "system volume information", ".git"}
# Files that run something. Bob shows them in their folder, and you decide.
RUNS = {".exe", ".bat", ".cmd", ".com", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".hta", ".msi", ".scr",
        ".lnk", ".reg", ".pif", ".url", ".jar", ".py", ".pyw", ".cpl", ".msc", ".appref-ms", ".settingcontent-ms"}


def known(name):
    # Downloads, Documents... where they really are, also when OneDrive or you moved them
    values = {"documents": "Personal", "pictures": "My Pictures", "music": "My Music", "videos": "My Video",
              "desktop": "Desktop", "downloads": "{374DE290-123F-4565-9164-39C4925E467B}"}
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
            path = Path(os.path.expandvars(winreg.QueryValueEx(key, values[name])[0]))
            if path.is_dir():
                return path
    except (ImportError, OSError, KeyError):
        pass
    return HOME / name.title()


def plain(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def alike(wanted, name):
    # 0 to 1. Every word there counts almost as much as the same name.
    a, b = plain(wanted), plain(name)
    if not a or not b:
        return 0.0
    if a == b or a.replace(" ", "") == b.replace(" ", ""):
        return 1.0
    words = b.split()
    if all(any(w == x or (len(w) > 2 and x.startswith(w)) for x in words) for w in a.split()):
        return 0.95 - min(0.15, 0.01 * (len(b) - len(a)))
    return SequenceMatcher(None, a.replace(" ", ""), b.replace(" ", "")).ratio() * 0.9


def walk(tops, deep, seconds):
    # Folders and files, the nearest first, until the time is up
    until = time.time() + seconds
    level = [Path(top) for top in dict.fromkeys(map(str, tops))]
    seen = set()
    for _ in range(deep):
        below = []
        for folder in level:
            if time.time() > until:
                return
            if str(folder).lower() in seen:
                continue
            seen.add(str(folder).lower())
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if entry.name.startswith((".", "~$")) or entry.name.lower() in SKIP:
                            continue
                        is_folder = entry.is_dir(follow_symlinks=False)
                        yield entry, is_folder
                        if is_folder:
                            below.append(Path(entry.path))
            except OSError:
                continue
        level = below


def find(name, folders, near=None, seconds=2.5, least=0.72):
    # The best match for a folder or a file, or None
    tops = [p for p in (near, known("desktop"), known("documents"), known("downloads"), HOME) if p]
    best, score = None, 0.0
    for entry, is_folder in walk(tops, 5, seconds):
        if is_folder != folders:
            continue
        stem = entry.name if folders else os.path.splitext(entry.name)[0]
        now = max(alike(name, stem), 0 if folders else alike(name, entry.name))
        if now > score:
            best, score = Path(entry.path), now
            if score == 1.0:
                break
    return best if score >= least else None


def explorer():
    # (window object, folder) of the Explorer window in front, or (None, None)
    try:
        now = user32().GetForegroundWindow()
        for window in shell().Windows():
            if window.HWND == now:
                return window, Path(window.Document.Folder.Self.Path)
    except Exception:
        pass
    return None, None


def show_in_folder(path):
    subprocess.Popen(f'explorer /select,"{path}"')


# ---- apps ----

BUILT_IN = {
    "notepad": "notepad.exe", "paint": "mspaint.exe", "calculator": "calc.exe", "calc": "calc.exe",
    "task manager": "taskmgr.exe", "control panel": "control.exe", "command prompt": "cmd.exe",
    "powershell": "powershell.exe", "terminal": "wt.exe", "file explorer": "explorer.exe",
    "explorer": "explorer.exe", "device manager": "devmgmt.msc", "disk management": "diskmgmt.msc",
    "disk cleanup": "cleanmgr.exe", "resource monitor": "resmon.exe", "event viewer": "eventvwr.msc",
    "services": "services.msc", "system information": "msinfo32.exe", "character map": "charmap.exe",
    "magnifier": "magnify.exe", "on screen keyboard": "osk.exe", "screen keyboard": "osk.exe",
    "snipping tool": "ms-screenclip:", "camera": "microsoft.windows.camera:", "photos": "ms-photos:",
    "store": "ms-windows-store:", "microsoft store": "ms-windows-store:", "clock": "ms-clock:",
    "settings": "ms-settings:", "windows settings": "ms-settings:",
}
SAID = {"vs code": "visual studio code", "code": "visual studio code", "chrome": "google chrome",
        "edge": "microsoft edge", "word": "word", "excel": "excel", "power point": "powerpoint",
        "obs": "obs studio", "note pad": "notepad", "brave browser": "brave"}
APPS_FILE = paths.DATA / "apps.json"


def apps():
    # name -> address, from your Start menu
    try:
        return json.loads(APPS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def learn_apps():
    # Asks Windows for the Start menu, at most once in some hours. In the background.
    try:
        if time.time() - APPS_FILE.stat().st_mtime < 6 * 3600:
            return
    except OSError:
        pass
    if os.name != "nt":
        return
    done = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
         "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"],
        capture_output=True, timeout=60, creationflags=NO_WINDOW)
    found = json.loads(done.stdout.decode("utf-8", "replace") or "[]")
    found = found if isinstance(found, list) else [found]
    names = {a["Name"]: a["AppID"] for a in found if a.get("Name") and a.get("AppID")}
    if names:
        APPS_FILE.write_text(json.dumps(names, ensure_ascii=False), encoding="utf-8")


def find_app(name, least=0.8):
    # (its name, how to start it), or None
    name = SAID.get(name, name)
    if name in BUILT_IN:
        return name, BUILT_IN[name]
    best, score = None, 0.0
    for title, address in apps().items():
        if re.search(r"\b(uninstall|help|readme|website|release notes)\b", title.lower()):
            continue
        now = alike(name, title)
        if now > score:
            best, score = (title, "shell:AppsFolder\\" + address), now
    return best if score >= least else None


def start_app(address):
    if address.startswith("shell:"):
        subprocess.Popen(["explorer.exe", address])
    else:
        os.startfile(address)


def ask_windows(line, timeout=15):
    # A line of PowerShell written by us, never words that were spoken
    done = subprocess.run(["powershell", "-NoProfile", "-Command", line], capture_output=True, text=True,
                          timeout=timeout, creationflags=NO_WINDOW)
    return done.stdout.strip() if done.returncode == 0 else ""
