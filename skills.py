# Everything Bob can do on this PC, one line each. The Tasks page of his window is made from this list.
import os
import random
import re
import shutil
import subprocess
import threading
import time
from collections import namedtuple
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote, quote_plus

import bangla
import paths
import pc

Skill = namedtuple("Skill", "group say about does pattern")
SKILLS = []

# Fixed answers, so they are saved in his voice
NO_FOLDER = "I can't find that folder, sir."
NO_FILE = "I can't find that file, sir."
NO_APP = "I can't find that app, sir."
NO_WINDOW = "There is no window for that, sir."
NOT_HERE = "This PC doesn't let me do that, sir."
SHOWN = "It can run something, so I only show it. You decide, sir."
TOP = "This is the top, sir."
THERE = "That one is already there."
MADE = "The folder is ready."
NOTED = "Noted."
NO_NOTES = "There are no notes yet."
FORGOTTEN = "Forgotten."
IN_A_MINUTE = "In one minute, sir. Say cancel shutdown to stop it."
NOTHING_TO_STOP = "Nothing was planned, sir."
STARTED = "The stopwatch is running."
NOT_STARTED = "The stopwatch is not running, sir."
ONLINE = "Yes, the internet works."
OFFLINE = "No, there is no internet right now."
NOTHING_COPIED = "There is no text on the clipboard."
FIXED = (NO_FOLDER, NO_FILE, NO_APP, NO_WINDOW, NOT_HERE, SHOWN, TOP, THERE, MADE, NOTED, NO_NOTES, FORGOTTEN,
         IN_A_MINUTE, NOTHING_TO_STOP, STARTED, NOT_STARTED, ONLINE, OFFLINE, NOTHING_COPIED)


class Shown(str):
    # An answer to read, not to hear
    pass


def quietly(one, command, answer):
    # In these groups you see at once that it worked, so he writes it instead of talking
    if not answer or one.group not in SILENT:
        return answer
    import jobs
    return Shown(command[:1].upper() + command[1:] if answer in (*jobs.DONE, *jobs.ON_IT) else answer)


def skill(group, say, about, pattern=None):
    # Without a pattern only the words of `say` count
    def keep(function):
        SKILLS.append(Skill(group, say, about, function, re.compile(pattern or re.escape(say.lower()))))
        return function
    return keep


def done():
    import jobs
    return random.choice(jobs.DONE)


def on_it():
    import jobs
    return random.choice(jobs.ON_IT)


def number(words):
    import jobs
    return jobs.to_number(words)


def many(count, one, more=None):
    return f"{count} {one if count == 1 else more or one + 's'}"


def size(count):
    for unit in ("bytes", "KB", "MB", "GB"):
        if count < 1000 or unit == "GB":
            return f"{count:.0f} {unit}" if unit in ("bytes", "KB") or count >= 100 else f"{count:.1f} {unit}"
        count /= 1000


# ---- folders and files ----

FILES = "Folders and files"
OPEN = r"(?:open|show|go to|show me|take me to|open up)(?: me)?"
here = None                  # the folder Bob is in


def go(folder, window=None):
    # In the Explorer window you are using, or else in a new one
    global here
    here = Path(folder)
    if window is not None:
        try:
            window.Navigate2(str(here))
            return on_it()
        except Exception:
            pass
    os.startfile(str(here))
    return on_it()


def where():
    # (Explorer window, folder): the one in front, or else where Bob was last
    window, folder = pc.explorer()
    return window, folder or here


def place_skill(name, words=None):
    @skill(FILES, f"Open {name}", f"Your {name} folder",
           rf"{OPEN} (?:my |the )?(?:{words or name})(?: folder)?")
    def _(m):
        return go(pc.known(name), pc.explorer()[0])


for _name, _words in (("downloads", "downloads?"), ("documents", "documents?"), ("pictures", "pictures?"),
                      ("desktop", "desktop"), ("music", "music"), ("videos", "videos")):
    if _name == "desktop":  # "show desktop" is about the windows
        skill(FILES, "Open the desktop folder", "Your desktop, as a folder", rf"{OPEN} (?:my |the )?desktop folder")(
            lambda m: go(pc.known("desktop"), pc.explorer()[0]))
    elif _name == "music":   # and "open music" may be an app
        skill(FILES, "Open the music folder", "Your music folder", rf"{OPEN} (?:my |the )?music folder")(
            lambda m: go(pc.known("music"), pc.explorer()[0]))
    else:
        place_skill(_name, _words)


@skill(FILES, "Open my home folder", "The folder with your name", rf"{OPEN} (?:my |the )?(?:home|user) folder")
def _(m):
    return go(pc.HOME, pc.explorer()[0])


@skill(FILES, "Open this PC", "All drives", rf"{OPEN} (?:this|my) (?:pc|computer)|{OPEN} (?:my |the )?drives")
def _(m):
    subprocess.Popen(["explorer.exe", "shell:MyComputerFolder"])
    return on_it()


@skill(FILES, "Open drive D", "Any drive, by its letter", rf"{OPEN} (?:the )?(?:drive ([a-z])|([a-z]) drive|disk ([a-z]))")
def _(m):
    drive = Path((m[1] or m[2] or m[3]).upper() + ":\\")
    return go(drive, pc.explorer()[0]) if drive.exists() else NO_FOLDER


@skill(FILES, "Open the recycle bin", "What you deleted", rf"{OPEN} (?:my |the )?(?:recycle bin|trash|bin)")
def _(m):
    subprocess.Popen(["explorer.exe", "shell:RecycleBinFolder"])
    return on_it()


@skill(FILES, "Open the screenshots folder", "The ones Bob took", rf"{OPEN} (?:my |the )?screen ?shots(?: folder)?")
def _(m):
    import jobs
    jobs.SHOT_FOLDER.mkdir(parents=True, exist_ok=True)
    return go(jobs.SHOT_FOLDER, pc.explorer()[0])


@skill(FILES, "Go up", "One folder up", r"go up(?: a folder| one folder| one)?|(?:open |go to )?(?:the )?parent folder")
def _(m):
    window, folder = where()
    if not folder:
        return NO_FOLDER
    return TOP if folder.parent == folder else go(folder.parent, window)


@skill(FILES, "Go into photos", "A folder inside this one", r"(?:go|move|get) (?:in ?to|inside|in) (?:the )?(.+?)(?: folder)?")
def _(m):
    window, folder = where()
    if folder and folder.is_dir():
        inside = [(pc.alike(m[1], p.name), p) for p in folder.iterdir() if p.is_dir()]
        score, best = max(inside, default=(0, None), key=lambda x: x[0])
        if score >= 0.72:
            return go(best, window)
    return open_folder(m[1])


def open_folder(name, least=0.72):
    window, folder = where()
    close = max(("downloads", "documents", "pictures", "videos", "desktop"),
                key=lambda k: SequenceMatcher(None, name.replace(" ", ""), k).ratio())
    if SequenceMatcher(None, name.replace(" ", ""), close).ratio() >= 0.78:  # "dloads", "down loads"
        return go(pc.known(close), window)
    found = pc.find(name, True, folder, least=least)
    return go(found, window) if found else NO_FOLDER


@skill(FILES, "Open the folder photos", "Any folder, searched by name",
       rf"{OPEN} (?:my |the |a )?folder (?:called |named )?(.+)|{OPEN} (?:my |the )?(.+) folder")
def _(m):
    return open_folder(m[1] or m[2])


@skill(FILES, "Open the file report", "Any file, searched by name. Programs are only shown",
       rf"{OPEN} (?:my |the |a )?(?:file|document|pdf|photo|picture|video) (?:called |named )?(?!explorer$)(.+)|{OPEN} (?:my |the )?(.+) file")
def _(m):
    return open_file(pc.find(m[1] or m[2], False, where()[1]))


def open_file(file):
    if not file:
        return NO_FILE
    if file.suffix.lower() in pc.RUNS:
        pc.show_in_folder(file)
        return SHOWN
    os.startfile(str(file))
    return on_it()


@skill(FILES, "Open my last download", "The newest file in Downloads",
       rf"{OPEN} (?:my |the )?(?:last|latest|newest) (?:download|file|downloaded file)")
def _(m):
    files = [p for p in pc.known("downloads").iterdir() if p.is_file() and p.suffix.lower() not in (".crdownload", ".tmp", ".part", ".ini")]
    return open_file(max(files, key=lambda p: p.stat().st_mtime, default=None))


@skill(FILES, "Find files called budget", "Shows every match in Explorer",
       r"(?:find|search for|look for|search) (?:my |the |all )?(?:files?|documents?|folders?) (?:called |named |with |about )?(.+)")
def _(m):
    os.startfile(f"search-ms:query={quote(m[1])}&crumb=location:{quote(str(pc.HOME))}")
    return on_it()


@skill(FILES, "What's in this folder", "Counts and names the newest",
       r"(?:what(?:'s| is)|show me what(?:'s| is)) in (?:this|the|here)(?: folder)?|(?:list|read) (?:this|the) folder|what(?:'s| is) here")
def _(m):
    folder = where()[1]
    return tell_folder(folder) if folder else NO_FOLDER


@skill(FILES, "What's in my downloads", "The same for a folder by name",
       r"(?:what(?:'s| is)|how many files are|how many files are there) in (?:my |the )?(downloads|documents|pictures|music|videos)(?: folder)?")
def _(m):
    return tell_folder(pc.known(m[1]))


def tell_folder(folder):
    try:
        items = [p for p in folder.iterdir() if not p.name.startswith(".") and p.name.lower() != "desktop.ini"]
    except OSError:
        return NO_FOLDER
    folders = [p for p in items if p.is_dir()]
    files = [p for p in items if p not in folders]
    if not items:
        return "It's empty, sir."
    newest = max(items, key=lambda p: p.stat().st_mtime)
    return f"{many(len(folders), 'folder')} and {many(len(files), 'file')}. The newest is {re.sub(r'[_-]+', ' ', newest.stem)[:60]}."


@skill(FILES, "How big is this folder", "Adds up all files in it", r"how (?:big|large) is (?:this|the|my) ?(downloads|documents|pictures|music|videos)?(?: folder)?")
def _(m):
    folder = pc.known(m[1]) if m[1] else where()[1]
    if not folder:
        return NO_FOLDER
    total, until = 0, time.time() + 6
    for base, _, names in os.walk(folder):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(base, name))
            except OSError:
                pass
        if time.time() > until:
            return f"More than {size(total)}, sir. I stopped counting."
    return f"{size(total)}, sir."


@skill(FILES, "Create a folder called notes", "In the folder you are in, or on the desktop",
       r"(?:create|make|add)(?: me)?(?: a| an)?(?: new)? folder (?:called|named) (.+)")
def _(m):
    name = re.sub(r'[<>:"/\\|?*.]', "", m[1]).strip()
    if not name or name.lower() in ("con", "prn", "aux", "nul"):
        return NO_FOLDER
    folder = (where()[1] or pc.known("desktop")) / name
    if folder.exists():
        return THERE
    folder.mkdir()
    return MADE


@skill(FILES, "Copy the folder path", "To paste it somewhere", r"copy (?:the |this )?(?:folder )?(?:path|address|location)(?: of (?:this|the) folder)?")
def _(m):
    folder = where()[1]
    if not folder:
        return NO_FOLDER
    import pyperclip
    pyperclip.copy(str(folder))
    return done()


# ---- apps ----

APPS = "Apps"
START = r"(?:open|open up|launch|run|start|start up|fire up)"


def app_skill(say, about, words=None):
    @skill(APPS, f"Open {say}", about, rf"{START} (?:the |my )?(?:{words or re.escape(say.lower())})(?: app)?")
    def _(m):
        pc.start_app(pc.find_app(say.lower())[1])
        return on_it()


for _say, _about, _words in (
        ("Notepad", "Plain text", "note ?pad"), ("Paint", "Draw", None), ("Task Manager", "What is running", None),
        ("File Explorer", "Your files", "(?:file )?explorer|files"), ("Command Prompt", "Black window for commands", "command prompt|cmd"),
        ("PowerShell", "Blue window for commands", "power ?shell"), ("Terminal", "Windows Terminal", None),
        ("Control Panel", "The old settings", None), ("Camera", "Your webcam", None), ("Clock", "Alarms and timers of Windows", None),
        ("Store", "Microsoft Store", "(?:microsoft )?store"), ("Snipping Tool", "Cut out a part of the screen", "snipping tool|snip"),
        ("Device Manager", "Drivers and devices", None), ("Resource Monitor", "What uses the PC, in detail", None),
        ("System Information", "All about this PC", None), ("Disk Cleanup", "Windows' own cleaner", None),
        ("Magnifier", "Makes the screen bigger", None), ("On-screen Keyboard", "Type with the mouse", "(?:on )?screen keyboard"),
        ("Character Map", "Special letters", None)):
    app_skill(_say, _about, _words)


def start_any(name, least=0.8):
    # Any app in your Start menu, or None if there is no such app
    found = pc.find_app(re.sub(r"^(?:the|my) | app$", "", name), least)
    if not found:
        return None
    pc.start_app(found[1])
    return on_it()


@skill(APPS, "Run Spotify", "Any app in your Start menu: Steam, Word, VS Code, Chrome...",
       r"(?:run|launch|start|open) (?:the )?(?:app|program|application) (.+)|(?:run|launch) (?:the |my )?(.+)")
def _(m):
    name = m[1] or m[2]
    if name in ("game", "game now"):
        import jobs
        return jobs.open_game()
    return start_any(name, 0.72) or NO_APP


@skill(APPS, "Switch to Chrome", "Brings an open window to the front",
       r"(?:switch|change|go back|jump) to (?:the |my )?(.+?)(?: window| app)?|bring up (?:the |my )?(.+)")
def _(m):
    import jobs
    name = m[1] or m[2]
    best = max(((window_score(name, t, p), w) for w, t, p in pc.open_windows()), default=(0, None), key=lambda x: x[0])
    if best[0] < 0.72:
        return NO_WINDOW
    jobs.bring_forward(best[1])
    return done()


def window_score(name, title, program):
    name = pc.SAID.get(name, name)
    return max(pc.alike(name, title), pc.alike(name, Path(program).stem))


@skill(APPS, "Close Notepad", "Asks any app to close. It still asks you to save",
       r"(?:close|quit|exit) (?:the )?(?:app|program|application) (.+)")
def _(m):
    return close_app(m[1])


def close_app(name):
    import jobs
    matches = [w for w, t, p in pc.open_windows() if window_score(name, t, p) >= 0.85]
    for window in matches:
        pc.user32().PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE, the same as clicking its X
    return jobs.CLOSED if matches else jobs.NOT_OPEN


@skill(APPS, "What is open", "Names the open windows",
       r"what(?:'s| is| apps are| windows are|'s all)?(?: currently)? (?:open|running)(?: right now)?|(?:list|show|read) (?:my |the )?open (?:apps|windows)")
def _(m):
    names = list(dict.fromkeys(Path(p).stem.replace("_", " ") for w, t, p in pc.open_windows() if p))
    if not names:
        return "Nothing, sir."
    more = f" and {len(names) - 6} more" if len(names) > 6 else ""
    return f"{', '.join(names[:6])}{more}."


@skill(APPS, "How many apps do I have", "Counts your Start menu", r"how many (?:apps|programs) do i have(?: installed)?")
def _(m):
    return f"{many(len(pc.apps()), 'app')} in your Start menu, sir."


# ---- windows settings ----

PAGES = "Windows settings"
for _say, _words, _page in (
        ("Wi-Fi", "wi ?fi|internet|network", "network-wifi"), ("Bluetooth", "blue ?tooth", "bluetooth"),
        ("Display", "display|screen|resolution", "display"), ("Sound", "sound|audio", "sound"),
        ("Night light", "night ?light", "nightlight"), ("Battery", "battery|power", "powersleep"),
        ("Update", "windows update|update|updates", "windowsupdate"), ("Storage", "storage|disk", "storagesense"),
        ("Apps", "apps|installed apps", "appsfeatures"), ("Startup apps", "start ?up apps|startup", "startupapps"),
        ("Default apps", "default apps", "defaultapps"), ("Personalisation", "personali[sz]ation|theme|themes", "personalization"),
        ("Wallpaper", "wallpaper|background", "personalization-background"), ("Mouse", "mouse", "mousetouchpad"),
        ("Keyboard", "keyboard|typing", "typing"), ("Notification", "notifications?", "notifications"),
        ("Date and time", "date and time|time|clock", "dateandtime"), ("Language", "language", "regionlanguage"),
        ("Printer", "printers?", "printers"), ("VPN", "vpn", "network-vpn"), ("Privacy", "privacy", "privacy"),
        ("Microphone", "microphone|mic", "privacy-microphone"), ("About", "about|system|pc", "about")):
    def _open_page(m, page=_page):
        os.startfile("ms-settings:" + page)
        return on_it()
    skill(PAGES, f"Open {_say.lower() if _say not in ('Wi-Fi', 'VPN', 'Bluetooth') else _say} settings", "In Windows",
          rf"{OPEN} (?:my |the )?(?:{_words}) settings?")(_open_page)


@skill(PAGES, "Turn on dark mode", "Windows and apps go dark", r"(?:turn on |switch to |use |go |enable )?(?:the )?dark (?:mode|theme)(?: on)?")
def _(m):
    return light(False)


@skill(PAGES, "Turn on light mode", "And back", r"(?:turn on |switch to |use |go |enable )?(?:the )?light (?:mode|theme)(?: on)?|(?:turn off|disable) (?:the )?dark (?:mode|theme)")
def _(m):
    return light(True)


def light(on):
    import ctypes
    import winreg
    from ctypes import wintypes
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(on))
    user = ctypes.WinDLL("user32")  # tell the open programs
    user.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPCWSTR,
                                         wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    user.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 2, 200, None)
    return done()


# ---- windows on the screen ----

WINDOWS = "Windows on the screen"
THIS = r"(?: (?:this|the|my|it|that))?(?: window)?"


def on_front(function):
    window = pc.front()
    if not window:
        return NO_WINDOW
    function(window)
    return done()


def show(how):
    return lambda window: pc.user32().ShowWindow(window, how)


@skill(WINDOWS, "Minimise this", "The window you are using", rf"minimi[sz]e{THIS}|hide this(?: window)?")
def _(m):
    return on_front(show(6))


@skill(WINDOWS, "Maximise this", "Fills the screen", rf"maximi[sz]e{THIS}|make (?:this|it)(?: window)? (?:big|bigger|full size)")
def _(m):
    return on_front(show(3))


@skill(WINDOWS, "Restore this", "Back to its own size", rf"(?:restore|un ?maximi[sz]e){THIS}|make (?:this|it)(?: window)? smaller")
def _(m):
    return on_front(show(9))


SIDES = {"left": (0, 0, .5, 1), "right": (.5, 0, .5, 1), "top": (0, 0, 1, .5), "bottom": (0, .5, 1, .5),
         "top left": (0, 0, .5, .5), "top right": (.5, 0, .5, .5), "bottom left": (0, .5, .5, .5),
         "bottom right": (.5, .5, .5, .5)}


@skill(WINDOWS, "Snap left", "Half the screen: left, right, top, bottom, or a corner like top left",
       r"(?:snap|dock|put|move)(?: this| the| it| this window| the window)? (?:to |on |in )?(?:the )?(?P<where>(?:top|bottom) (?:left|right)|left|right|top|bottom)(?: side| half| corner)?")
def _(m):
    return on_front(lambda window: pc.place(window, *SIDES[m["where"]]))


@skill(WINDOWS, "Center this", "In the middle of the screen", rf"(?:center|centre){THIS}|(?:put|move) (?:this|it|this window) (?:in|to) the (?:middle|center|centre)")
def _(m):
    return on_front(lambda window: pc.place(window, .15, .1, .7, .8))


@skill(WINDOWS, "Close this window", "It still asks you to save", r"close (?:this|the|that)(?: window| app)")
def _(m):
    import jobs
    window = pc.front()
    if not window:
        return NO_WINDOW
    pc.user32().PostMessageW(window, 0x0010, 0, 0)
    return jobs.CLOSED


@skill(WINDOWS, "Show the desktop", "Minimises everything", r"(?:show|go to)(?: me)? (?:the |my )?desktop|minimi[sz]e (?:everything|all|all windows)|hide (?:everything|all windows)")
def _(m):
    pc.shell().MinimizeAll()
    return done()


@skill(WINDOWS, "Bring everything back", "Undoes that", r"(?:bring|get) (?:everything|the windows|my windows|all windows) back|restore (?:everything|all windows|all)")
def _(m):
    pc.shell().UndoMinimizeALL()
    return done()


@skill(WINDOWS, "Switch window", "The one you used before", r"(?:switch|next|change|last|previous|other) windows?|go back to the (?:last|other) window")
def _(m):
    import jobs
    pc.front()
    windows = [w for w, t, p in pc.open_windows() if not pc.user32().IsIconic(w)]
    if len(windows) < 2:
        return NO_WINDOW
    jobs.bring_forward(windows[1])
    return done()


@skill(WINDOWS, "Tile my windows", "The last two side by side", r"(?:tile|split) (?:my |the )?(?:windows|screen)|(?:put )?(?:them |my windows )?side by side")
def _(m):
    windows = [w for w, t, p in pc.open_windows() if not pc.user32().IsIconic(w)][:2]
    if len(windows) < 2:
        return NO_WINDOW
    pc.place(windows[0], *SIDES["left"])
    pc.place(windows[1], *SIDES["right"])
    return done()


@skill(WINDOWS, "Keep this on top", "Above all other windows", r"(?:keep|put|pin) (?:this|it|this window|the window) (?:always )?on top|always on top")
def _(m):
    return on_front(lambda window: pc.user32().SetWindowPos(window, -1, 0, 0, 0, 0, 0x13))


@skill(WINDOWS, "Stop keeping it on top", "An ordinary window again", r"(?:stop keeping|don't keep|do not keep) (?:this|it|this window) on top|un ?pin (?:this|it|this window)|not on top")
def _(m):
    return on_front(lambda window: pc.user32().SetWindowPos(window, -2, 0, 0, 0, 0, 0x13))


# ---- keys ----

def key_skill(group, say, about, keys, pattern=None, times=1):
    @skill(group, say, about, pattern)
    def _(m):
        if not pc.front():
            return NO_WINDOW
        pc.press(*keys, times=times)
        return done()


WEB = "Browser and pages"
A = r"(?: a| the| this| my)?"
for _row in (
        ("New tab", "In the browser in front", ("ctrl", "t"), rf"(?:open{A} )?new tab"),
        ("Close this tab", "Only the tab you see", ("ctrl", "w"), r"close (?:this |the )?tab"),
        ("Bring the tab back", "The one you just closed", ("ctrl", "shift", "t"), r"(?:bring|get)(?: back)? (?:the|that|my)(?: last| closed)? tab(?: back)?|(?:reopen|undo close)(?: the| that| my)?(?: last| closed)? tab"),
        ("Next tab", "One to the right", ("ctrl", "tab"), r"(?:go to )?(?:the )?next tab"),
        ("Previous tab", "One to the left", ("ctrl", "shift", "tab"), r"(?:go to )?(?:the )?(?:previous|last) tab"),
        ("Refresh the page", "Loads it again", ("f5",), r"(?:refresh|reload)(?: the| this)?(?: page| tab)?"),
        ("Go back", "The page before", ("alt", "left"), r"go back(?: a page| one page)?|(?:previous|last) page"),
        ("Go forward", "And the next one", ("alt", "right"), r"go forward(?: a page| one page)?|next page"),
        ("Zoom in", "Bigger", ("ctrl", "plus"), r"zoom in|make (?:the )?text bigger"),
        ("Zoom out", "Smaller", ("ctrl", "minus"), r"zoom out|make (?:the )?text smaller"),
        ("Reset the zoom", "Normal size", ("ctrl", "0"), r"(?:reset|normal)(?: the)? zoom|zoom (?:reset|normal)"),
        ("Go to the top", "Of the page", ("ctrl", "home"), r"(?:go|scroll) (?:all the way )?(?:to the (?:top|start)|up to the top)(?: of the page)?"),
        ("Go to the bottom", "Of the page", ("ctrl", "end"), r"(?:go|scroll) (?:all the way )?(?:to the (?:bottom|end)|down to the bottom)(?: of the page)?"),
        ("Full screen", "On and off", ("f11",), r"(?:go |make (?:this|it) )?full ?screen|(?:exit|leave) full ?screen"),
        ("Bookmark this", "Saves the page", ("ctrl", "d"), r"bookmark(?: this| the)?(?: page)?"),
        ("Show my history", "Pages you visited", ("ctrl", "h"), r"(?:open|show)(?: me)?(?: my| the)?(?: browser)? history"),
        ("Go to the address bar", "Then type", ("ctrl", "l"), r"(?:go to |select )?(?:the )?address bar")):
    key_skill(WEB, *_row)


@skill(WEB, "Scroll down", "Or up. Add “a lot” for more", r"scroll (down|up)(?: (a lot|more|a little|a bit))?|page (down|up)")
def _(m):
    if not pc.front():
        return NO_WINDOW
    pc.press("page " + (m[1] or m[3]), times={"a lot": 5, "more": 2}.get(m[2], 1))
    return ""


@skill(WEB, "Find chapter two on this page", "Ctrl+F with your words", r"find (.+) (?:on|in) (?:this|the) page")
def _(m):
    if not pc.front():
        return NO_WINDOW
    pc.press("ctrl", "f")
    time.sleep(0.3)
    pc.write(m[1])
    pc.press("enter")
    return done()


KEYBOARD = "Keyboard and clipboard"
for _row in (
        ("Copy that", "What you selected", ("ctrl", "c"), r"copy(?: that| this| it)?"),
        ("Paste", "What you copied", ("ctrl", "v"), r"paste(?: that| this| it)?(?: here)?"),
        ("Cut that", "Copies and removes", ("ctrl", "x"), r"cut(?: that| this| it)?"),
        ("Undo", "One step back", ("ctrl", "z"), r"undo(?: that| this| it)?"),
        ("Redo", "One step forward", ("ctrl", "y"), r"redo(?: that| this| it)?"),
        ("Select everything", "Ctrl+A", ("ctrl", "a"), r"select (?:all|everything)"),
        ("Save this", "Ctrl+S", ("ctrl", "s"), r"save(?: this| that| it| the file| my work)?"),
        ("Print this", "Opens the print window", ("ctrl", "p"), r"print(?: this| that| it| the page)?"),
        ("Press enter", "One key", ("enter",), r"(?:press|hit) enter|new line"),
        ("Press escape", "One key", ("escape",), r"(?:press|hit) (?:escape|esc)"),
        ("Press space", "One key", ("space",), r"(?:press|hit) (?:the )?space(?: ?bar)?"),
        ("Press tab", "One key", ("tab",), r"(?:press|hit) tab"),
        ("Delete the last word", "Ctrl+Backspace", ("ctrl", "backspace"), r"(?:delete|remove|erase) (?:the |that )?(?:last )?word")):
    key_skill(KEYBOARD, *_row)


@skill(KEYBOARD, "Type good morning", "Writes your words where the cursor is", r"(?:type|write(?! down))(?: out)? (.+)")
def _(m):
    if not pc.front():
        return NO_WINDOW
    return done() if pc.write(m[1]) else NOT_HERE


@skill(KEYBOARD, "Read the clipboard", "Says what you copied", r"(?:read|what(?:'s| is) (?:on|in))(?: me)? (?:the |my )?clipboard")
def _(m):
    import pyperclip
    text = " ".join(pyperclip.paste().split())
    if not text:
        return NOTHING_COPIED
    return text if len(text) <= 300 else text[:300].rsplit(" ", 1)[0] + ", and so on."


@skill(KEYBOARD, "Clear the clipboard", "Nothing left to paste", r"(?:clear|empty) (?:the |my )?clipboard")
def _(m):
    import pyperclip
    pyperclip.copy("")
    return done()


# ---- sound and screen ----

MEDIA = "Sound and screen"


@skill(MEDIA, "Next song", "In whatever is playing", r"(?:play (?:the )?)?next (?:song|track|video)|skip(?: this| the)?(?: song| track| video| one)?")
def _(m):
    pc.press("next track")
    return done()


@skill(MEDIA, "Previous song", "One back", r"(?:play (?:the )?)?(?:previous|last) (?:song|track|video)")
def _(m):
    pc.press("previous track")
    return done()


def speakers():
    from pycaw.pycaw import AudioUtilities
    return AudioUtilities.GetSpeakers().EndpointVolume


@skill(MEDIA, "Mute the sound", "The whole PC", r"mute(?: (?:the |my )?(?:sound|pc|computer|speakers|audio|volume|everything))?")
def _(m):
    speakers().SetMute(1, None)
    return ""


@skill(MEDIA, "Unmute the sound", "And back", r"(?:un ?mute|turn on) (?:the |my )?(?:sound|pc|computer|speakers|audio|volume|everything)|un ?mute")
def _(m):
    speakers().SetMute(0, None)
    return done()


@skill(MEDIA, "How loud is it", "Says the volume", r"how loud is (?:it|the pc|the sound)|what(?:'s| is) the volume")
def _(m):
    sound = speakers()
    return f"{round(sound.GetMasterVolumeLevelScalar() * 100)} percent{', but muted' if sound.GetMute() else ''}."


BRIGHT = "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness -ErrorAction Stop | Select-Object -First 1).CurrentBrightness"


def brightness(level):
    level = max(0, min(100, int(level)))
    ok = pc.ask_windows("$m = Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods -ErrorAction Stop; "
                        f"$m | Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Timeout=1;Brightness={level}}} | Out-Null; 'ok'")
    return done() if ok == "ok" else NOT_HERE


@skill(MEDIA, "Brightness 60", "Laptop screens only", r"(?:set |turn |change )?(?:the |my )?(?:screen )?brightness (?:to |at )?(.+?)(?: percent)?")
def _(m):
    if m[1] in ("up", "down"):
        return dim(20 if m[1] == "up" else -20)
    level = number(m[1])
    return brightness(level) if level is not None and level <= 100 else None


@skill(MEDIA, "Make the screen darker", "Or brighter", r"(?:make (?:the |my )?screen |turn (?:the |my )?brightness )(darker|brighter|up|down)|(?:dim|brighten) (?:the |my )?screen|(?:increase|decrease|raise|lower) (?:the |my )?(?:screen )?brightness")
def _(m):
    return dim(-20 if m[1] in ("darker", "down") or m[0].startswith(("dim", "decrease", "lower")) else 20)


def dim(by):
    now = pc.ask_windows(BRIGHT)
    return brightness(int(now) + by) if now.isdigit() else NOT_HERE


@skill(MEDIA, "Turn off the screen", "Move the mouse to wake it", r"(?:turn|switch) off (?:the |my )?(?:screen|monitor|display)|(?:turn|switch) (?:the |my )?(?:screen|monitor|display) off")
def _(m):
    threading.Timer(1.5, lambda: pc.user32().PostMessageW(0xFFFF, 0x0112, 0xF170, 2)).start()
    return on_it()


# ---- this PC ----

THIS_PC = "This PC"


@skill(THIS_PC, "How much battery is left", "And if it is charging", r"(?:how much|how is|how's|what(?:'s| is))(?: the| my)? battery(?: is left| level| do i have| left| doing)?(?: left)?|battery(?: level)?|is (?:it|the battery|my laptop) charging")
def _(m):
    import ctypes

    class Power(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ubyte) for n in ("line", "flag", "percent", "saver")] + [("left", ctypes.c_ulong), ("full", ctypes.c_ulong)]
    power = Power()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(power))
    if power.percent > 100 or power.flag & 128:
        return "This PC has no battery, sir."
    return f"{power.percent} percent{', and charging' if power.line == 1 else ''}."


@skill(THIS_PC, "How busy is the processor", "Measures for half a second", r"how (?:busy|hard)(?: is)?(?: the| my)? (?:processor|cpu|pc|computer)(?: working)?|(?:what(?:'s| is) the )?(?:cpu|processor)(?: usage| use| load)?")
def _(m):
    import psutil
    return f"{psutil.cpu_percent(0.5):.0f} percent."


@skill(THIS_PC, "How much memory is in use", "Of the whole PC", r"how much (?:memory|ram)(?: is(?: being)?(?: in use| used| free| left)?| do i have)?|(?:what(?:'s| is) the )?(?:ram|memory)(?: usage| use)")
def _(m):
    import psutil
    memory = psutil.virtual_memory()
    return f"{(memory.total - memory.available) / 2**30:.1f} of {memory.total / 2**30:.0f} gigabytes, {memory.percent:.0f} percent."


@skill(THIS_PC, "What uses the most memory", "The three biggest programs", r"(?:what|which app|which program)(?:'s| is)?(?: using| uses| eating)?(?: up)?(?: all)?(?: the)?(?: most)?(?: my)? (?:memory|ram)")
def _(m):
    import psutil
    total = {}
    for process in psutil.process_iter():
        try:
            name = os.path.splitext(process.name())[0]
            total[name] = total.get(name, 0) + process.memory_info().rss
        except (psutil.Error, OSError):
            pass  # it has just ended, or Windows keeps it to itself
    top = sorted(total.items(), key=lambda x: -x[1])[:3]
    return ", ".join(f"{name} with {size(count)}" for name, count in top) + "."


@skill(THIS_PC, "How much memory do you use", "Bob himself", r"how much (?:memory|ram) (?:do you|does bob|are you) (?:use|using|need|take)|how big are you")
def _(m):
    import psutil
    me = psutil.Process()
    ears = sum(p.memory_info().rss for p in me.children() if p.is_running())
    return f"{size(me.memory_info().rss)}{f', and {size(ears)} for my ears right now' if ears else ''}."


@skill(THIS_PC, "How much space is left", "On every drive", r"how much (?:disk |storage |free )?(?:space|storage)(?: is| do i have)?(?: left| free)?(?: on (?:drive ([a-z])|([a-z])(?: drive)?|my (?:disk|pc|computer)))?|(?:free )?disk space")
def _(m):
    letters = m[1] or m[2] or "cdefgh"
    parts = []
    for letter in letters.upper():
        try:
            use = shutil.disk_usage(letter + ":\\")
            parts.append(f"{use.free / 2**30:.0f} gigabytes on {letter}")
        except OSError:
            pass
    return ", ".join(parts) + "." if parts else NO_FOLDER


@skill(THIS_PC, "How long has the PC been on", "Since the last start", r"how long (?:has|have) (?:the pc|this pc|the computer|my pc|my computer|it|you) been (?:on|running|up)|up ?time")
def _(m):
    import ctypes
    ticks = ctypes.windll.kernel32.GetTickCount64
    ticks.restype = ctypes.c_ulonglong
    return in_words(ticks() // 1000) + "."


@skill(THIS_PC, "What's my IP address", "In your own network", r"what(?:'s| is) (?:my |the )?(?:local )?ip(?: address)?|(?:my )?ip address")
def _(m):
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
        try:
            line.connect(("192.0.2.1", 9))  # sends nothing: only asks Windows which way it would go
            return line.getsockname()[0].replace(".", " dot ") + "."
        except OSError:
            return OFFLINE


@skill(THIS_PC, "Is the internet working", "Tries one address", r"(?:is|does) (?:the |my )?(?:internet|wi ?fi)(?: connection)? (?:working|work|on|ok|up|down)|am i online|do i have internet")
def _(m):
    import socket
    try:
        socket.create_connection(("one.one.one.one", 443), 3).close()
        return ONLINE
    except OSError:
        return OFFLINE


@skill(THIS_PC, "Which Wi-Fi is this", "Its name", r"(?:which|what) (?:wi ?fi|network)(?: is this| am i on| am i using)?|what(?:'s| is) (?:my |the )?(?:wi ?fi|network)(?: name| called)?")
def _(m):
    out = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, creationflags=pc.NO_WINDOW).stdout
    found = re.search(r"^\s*SSID\s*:\s*(.+?)\s*$", out.decode("utf-8", "replace"), re.M)
    return f"{found[1]}." if found else NOT_HERE


@skill(THIS_PC, "What's this PC called", "Its name in the network", r"what(?:'s| is) (?:this |my |the )?(?:pc|computer)(?: called|'s name| name)")
def _(m):
    import platform
    return platform.node() + "."


@skill(THIS_PC, "Which Windows is this", "Version and build", r"(?:which|what)(?: version of)? windows(?: version)?(?: is this| do i have| am i on)?")
def _(m):
    import sys
    build = sys.getwindowsversion().build
    return f"Windows {11 if build >= 22000 else 10}, build {build}."


@skill(THIS_PC, "How big is my screen", "In pixels", r"how big is (?:my |the )?(?:screen|monitor)|what(?:'s| is) (?:my |the )?(?:screen )?resolution")
def _(m):
    user = pc.user32()
    return f"{user.GetSystemMetrics(0)} by {user.GetSystemMetrics(1)}."


POWER = "Lock and power"


@skill(POWER, "Lock the PC", "Your password opens it again", r"lock(?: (?:the |my |this )?(?:pc|computer|screen|laptop|it))?")
def _(m):
    pc.user32().LockWorkStation()
    return ""


@skill(POWER, "Put the PC to sleep", "After three seconds", r"(?:put (?:the |my |this )?(?:pc|computer|laptop) to sleep|(?:go to )?sleep(?: mode)?)")
def _(m):
    import ctypes
    threading.Timer(3, lambda: ctypes.WinDLL("powrprof").SetSuspendState(0, 0, 0)).start()
    return on_it()


def shutdown(*how):
    return subprocess.run(["shutdown", *how], capture_output=True, creationflags=pc.NO_WINDOW).returncode


@skill(POWER, "Shut down the PC", "In one minute, so you can still cancel it", r"(?:shut ?down|turn off|power off) (?:the |my |this )?(?:pc|computer|laptop)|(?:shut|turn) (?:the |my |this )?(?:pc|computer|laptop) (?:down|off)")
def _(m):
    return NOT_HERE if shutdown("/s", "/t", "60") else IN_A_MINUTE


@skill(POWER, "Restart the PC", "In one minute, so you can still cancel it", r"(?:restart|reboot) (?:the |my |this )?(?:pc|computer|laptop)")
def _(m):
    return NOT_HERE if shutdown("/r", "/t", "60") else IN_A_MINUTE


@skill(POWER, "Cancel shutdown", "Also stops a restart", r"(?:cancel|stop|abort|don't|do not)(?: the)? (?:shut ?down|restart|reboot)(?: the pc| the computer| my pc)?")
def _(m):
    import tasks
    return NOTHING_TO_STOP if shutdown("/a") else tasks.CANCELLED


# ---- time, numbers and fun ----

TIME = "Time and dates"
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def in_words(seconds):
    seconds = int(seconds)
    parts = [many(seconds // 86400, "day"), many(seconds // 3600 % 24, "hour"), many(seconds // 60 % 60, "minute"), many(seconds % 60, "second")]
    real = [p for p in parts if not p.startswith("0 ")][:2]
    return " and ".join(real) or "no time"


@skill(TIME, "What time is it", "Now", r"what(?:'s| is) the time|what time is it(?: now)?|(?:tell me )?the time")
def _(m):
    now = time.localtime()
    return f"It's {now.tm_hour % 12 or 12}:{now.tm_min:02d} {'AM' if now.tm_hour < 12 else 'PM'}."


@skill(TIME, "What's the date", "Today", r"what(?:'s| is) (?:the |today's )?date(?: today)?|what day is (?:it|today)|what(?:'s| is) today")
def _(m):
    now = time.localtime()
    return f"{DAYS[now.tm_wday]}, {now.tm_mday} {MONTHS[now.tm_mon - 1].title()}."


def a_date(text):
    # "25 december", "december 25th", "christmas" -> the next one, or None
    import datetime
    names = {"christmas": (25, 12), "christmas eve": (24, 12), "new year": (1, 1), "new years": (1, 1), "new year's": (1, 1),
             "halloween": (31, 10), "valentine's day": (14, 2), "new year's eve": (31, 12)}
    text = re.sub(r"^the |(?<=\d)(?:st|nd|rd|th)\b| of(?= )", "", text.strip())
    day = names.get(text)
    if not day:
        found = re.fullmatch(r"(?:(?P<d>\d{1,2}) (?P<m>[a-z]+)|(?P<m2>[a-z]+) (?P<d2>\d{1,2}))", text)
        month = found and (found["m"] or found["m2"])
        if month not in MONTHS:
            return None
        day = int(found["d"] or found["d2"]), MONTHS.index(month) + 1
    today = datetime.date.today()
    for year in range(today.year, today.year + 9):
        try:
            date = datetime.date(year, day[1], day[0])
        except ValueError:
            continue
        if date >= today:
            return date
    return None


@skill(TIME, "How many days until 25 December", "Also until Christmas or New Year", r"how (?:many days|long)(?: is it| are there| left)? (?:until|till|to|before) (.+)")
def _(m):
    import datetime
    date = a_date(m[1])
    if not date:
        return None
    left = (date - datetime.date.today()).days
    return "That's today, sir." if not left else f"{many(left, 'day')}, sir."


@skill(TIME, "What day is 14 February", "The day of the week", r"what day (?:is|will|does)(?: it be on)? (.+?)(?: fall on| be)?")
def _(m):
    date = a_date(m[1])
    return f"{DAYS[date.weekday()]}, in {date.year}." if date else None


@skill(TIME, "Which week is this", "The number of the week", r"(?:which|what) week(?: number)?(?: is (?:this|it))?")
def _(m):
    import datetime
    return f"Week {datetime.date.today().isocalendar().week}."


_watch = None


@skill(TIME, "Start the stopwatch", "Counts up", r"(?:start|begin|reset)(?: the| a)? stop ?watch")
def _(m):
    global _watch
    _watch = time.time()
    return STARTED


@skill(TIME, "Stop the stopwatch", "Says the time", r"stop(?: the| my)? stop ?watch")
def _(m):
    global _watch
    if _watch is None:
        return NOT_STARTED
    passed, _watch = time.time() - _watch, None
    return in_words(passed) + "."


@skill(TIME, "How long is the stopwatch running", "Without stopping it", r"(?:how long is|check|what(?:'s| is))(?: the| my| on the)? stop ?watch(?: running| at)?")
def _(m):
    return NOT_STARTED if _watch is None else in_words(time.time() - _watch) + "."


FUN = "Numbers and fun"


@skill(FUN, "Flip a coin", "Heads or tails", r"(?:flip|toss)(?: a| the)? coin|heads or tails")
def _(m):
    return random.choice(("Heads.", "Tails."))


@skill(FUN, "Roll a dice", "Or two dice", r"(?:roll|throw)(?: a| the)?(?: (.+?))? (?:dice|die)")
def _(m):
    count = number(m[1] or "one")
    if not isinstance(count, int) or not 1 <= count <= 10:
        return None
    rolls = [random.randint(1, 6) for _ in range(count)]
    return f"{rolls[0]}." if count == 1 else f"{', '.join(map(str, rolls))}. Together {sum(rolls)}."


@skill(FUN, "Pick a number between 1 and 100", "Any two numbers", r"(?:pick|choose|give me|say)(?: a)?(?: random)? number (?:between|from) (.+?) (?:and|to) (.+)")
def _(m):
    low, high = number(m[1]), number(m[2])
    if low is None or high is None:
        return None
    return f"{random.randint(*sorted((int(low), int(high))))}."


@skill(FUN, "Choose between tea or coffee", "Bob decides", r"(?:choose|pick|decide)(?: between| from)? (.+? or .+)")
def _(m):
    return random.choice(re.split(r" or ", m[1])).strip().capitalize() + ", sir."


@skill(FUN, "Spell necessary", "Letter by letter", r"(?:spell|how do you spell) ([a-z']+)")
def _(m):
    return ", ".join(m[1].replace("'", "").upper()) + "."


UNITS = {  # name -> (kind, how many of the smallest)
    "millimeter": ("l", .001), "centimeter": ("l", .01), "meter": ("l", 1), "kilometer": ("l", 1000), "inch": ("l", .0254),
    "foot": ("l", .3048), "yard": ("l", .9144), "mile": ("l", 1609.344), "gram": ("w", .001), "kilogram": ("w", 1),
    "kilo": ("w", 1), "pound": ("w", .45359237), "ounce": ("w", .028349523125), "ton": ("w", 1000),
    "liter": ("v", 1), "milliliter": ("v", .001), "gallon": ("v", 3.785411784), "cup": ("v", .2365882365),
    "second": ("t", 1), "minute": ("t", 60), "hour": ("t", 3600), "day": ("t", 86400), "week": ("t", 604800)}
SHORT = {"mm": "millimeter", "cm": "centimeter", "km": "kilometer", "kg": "kilogram", "feet": "foot", "inches": "inch",
         "metres": "meter", "metre": "meter", "kilometres": "kilometer", "kilometre": "kilometer", "litres": "liter",
         "litre": "liter", "lbs": "pound", "tonnes": "ton", "tonne": "ton", "centimetres": "centimeter", "centimetre": "centimeter"}


def unit(word):
    word = SHORT.get(word, word)
    return word if word in UNITS else word[:-1] if word.endswith("s") and word[:-1] in UNITS else None


@skill(FUN, "What is 5 miles in kilometers", "Length, weight, volume, time", r"(?:what(?:'s| is) |convert |how (?:much|many) (?:is |are )?)?(.+) ([a-z]+) (?:in ?to|in|to) ([a-z]+)")
def _(m):
    amount, a, b = number(m[1]), unit(m[2]), unit(m[3])
    if amount is None or not a or not b or UNITS[a][0] != UNITS[b][0]:
        return None
    return f"{amount * UNITS[a][1] / UNITS[b][1]:.4g} {m[3]}."


@skill(FUN, "What is 100 degrees Fahrenheit in Celsius", "And the other way", r"(?:what(?:'s| is) |convert )?(minus )?(.+?)(?: degrees?)? (celsius|fahrenheit) (?:in|to|into) (celsius|fahrenheit)")
def _(m):
    degrees = number(m[2])
    if degrees is None or m[3] == m[4]:
        return None
    degrees = -degrees if m[1] else degrees
    result = (degrees - 32) * 5 / 9 if m[4] == "celsius" else degrees * 9 / 5 + 32
    return f"{result:.4g} degrees."


JOKES = ("Why do programmers mix up Halloween and Christmas? Because Oct 31 is Dec 25.",
         "I would tell you a joke about UDP, but you might not get it.",
         "There are 10 kinds of people: those who know binary, and those who don't.",
         "I told my computer I needed a break. It froze.", "Why was the cell phone wearing glasses? It lost its contacts.",
         "A byte walks into a bar and orders a pint. The barman asks: why so blue? Parity error, it says. I thought you looked a bit off.")


@skill(FUN, "Tell me a joke", "He knows a few", r"(?:tell me |say |give me )?(?:a|another) joke|make me laugh")
def _(m):
    return random.choice(JOKES)


@skill(FUN, "Say good evening everyone", "He repeats your words", r"(?:say|repeat after me|repeat) (.+)")
def _(m):
    return m[1].capitalize() + "."


@skill(FUN, "What can you do", "Opens this list", r"what can (?:you|bob) do|(?:show me |open )?(?:your |the )?(?:tasks|commands)(?: list)?|help(?: me)?")
def _(m):
    if on_help:
        on_help()
    return f"{len(SKILLS)} things on my list, and any app you have."


on_help = None               # the window puts "open the Tasks page" here


NOTES = "Notes"
NOTE_FILE = paths.DATA / "notes.txt"


def notes():
    try:
        return [line for line in NOTE_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    except OSError:
        return []


@skill(NOTES, "Note that the meeting is on Monday", "Kept in a text file on this PC", r"(?:make a |take a )?note(?: that| down)? (?!s\b)(.+)|write down (.+)")
def _(m):
    with NOTE_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{time.strftime('%Y-%m-%d %H:%M')}  {m[1] or m[2]}\n")
    return NOTED


@skill(NOTES, "Read my notes", "The last five", r"(?:read|what are|tell me)(?: me)?(?: my| the)? notes")
def _(m):
    last = [line[18:] for line in notes()[-5:]]
    return ". ".join(last) + "." if last else NO_NOTES


@skill(NOTES, "Open my notes", "The file itself", r"(?:open|show)(?: me)?(?: my| the)? notes")
def _(m):
    if not notes():
        return NO_NOTES
    os.startfile(str(NOTE_FILE))
    return on_it()


@skill(NOTES, "Delete my last note", "Only the last one", r"(?:delete|remove|forget)(?: my| the)? last note")
def _(m):
    lines = notes()
    if not lines:
        return NO_NOTES
    temp = NOTE_FILE.with_suffix(".tmp")
    temp.write_text("".join(line + "\n" for line in lines[:-1]), encoding="utf-8")
    temp.replace(NOTE_FILE)
    return FORGOTTEN


# ---- the web ----

SEARCH = "Look something up"


def web(say, about, pattern, address):
    @skill(SEARCH, say, about, pattern)
    def _(m):
        import jobs
        jobs.open_page(address + quote_plus(next(g for g in m.groups() if g)))
        return on_it()


web("Wikipedia black holes", "Opens the article", r"(?:search )?wikipedia(?: for)? (.+)|(?:search|look up) (.+) on wikipedia", "https://en.wikipedia.org/wiki/Special:Search?search=")
web("Directions to the airport", "Google Maps", r"(?:get |show me )?(?:directions|the way|navigate) to (.+)|(?:show me |find )?(.+) on (?:the |google )?maps?", "https://www.google.com/maps/search/")
web("Translate good night", "Google Translate", r"translate (.+)", "https://translate.google.com/?op=translate&text=")
web("Show me pictures of cats", "Google Images", r"(?:show me |search |find )?(?:pictures|images|photos) of (.+)", "https://www.google.com/search?udm=2&q=")
web("News about football", "Google News", r"(?:show me |what(?:'s| is) |get me )?(?:the )?news (?:about|on) (.+)", "https://news.google.com/search?q=")
web("Weather in …", "Any city or country", r"(?:what(?:'s| is) |how(?:'s| is) )?(?:the )?weather (?:in|for|like in) (.+)", "https://www.google.com/search?q=weather+")
web("What does ambitious mean", "Its meaning", r"what does (.+) mean|(?:define|meaning of) (.+)", "https://www.google.com/search?q=define+")
web("Search GitHub for snake game", "Projects", r"(?:search )?git ?hub for (.+)", "https://github.com/search?q=")
web("Search Amazon for headphones", "Shop", r"(?:search )?amazon for (.+)|(?:search for |find )?(.+) on amazon", "https://www.amazon.com/s?k=")
web("Search YouTube for guitar lessons", "Only the results; “play” starts one", r"(?:search )?you ?tube for (.+)", "https://www.youtube.com/results?search_query=")


@skill(SEARCH, "How's the weather", "Where you are", r"(?:what(?:'s| is) |how(?:'s| is) )?(?:the )?weather(?: like)?(?: today| now| outside| tomorrow)?")
def _(m):
    import jobs
    jobs.open_page("https://www.google.com/search?q=weather")
    return on_it()


# ---- what jobs.py and tasks.py have always done, for the list in the window ----

def older(group, *lines):
    for say, about in lines:
        SKILLS.append(Skill(group, say, about, None, None))


BANGLA = "বাংলা"
for _one in (*bangla.COMMANDS, bangla.SOUND_LINE):
    SKILLS.append(Skill(BANGLA, _one.say, _one.about, None, None))


older("Music and video", ("Play …", "Any song or video: the first one on YouTube, in the size you chose under System"),
      ("Play … in a window", "Or “full screen”, or “in the corner”"),
      ("Play … in picture in picture top left", "Small, in that corner, above everything"),
      ("Move the video to the bottom left", "Any corner"), ("Picture in picture off", "An ordinary window again"),
      ("Pause the music", "And “resume”"), ("Stop the music", "Closes Bob's player"))
older(MEDIA, ("Volume 40", "Also “volume up” and “volume down”"), ("Browser volume 30", "Only the browser"),
      ("Take a screenshot", "Saved in Pictures, BOB"), ("Open the screenshot", "The last one"),
      ("Search my screen", "Sends a picture of the screen to Google Lens"),
      ("Search my last screenshot", "The same with the last one"))
older("Lists and reminders", ("Add milk to my list", "Your to-do list"), ("What's on my list", "Reads it"),
      ("Cross off milk", "Done with it"), ("Clear my list", "Empty again"), ("Set a timer for 10 minutes", "He says when it's over"),
      ("Remind me at 5 30 pm to call home", "At a time"), ("Remind me to stretch in 20 minutes", "Or after a while"),
      ("What are my reminders", "What is waiting"), ("Cancel my reminders", "All of them"))
older(FUN, ("What is 25 times 4", "Sums"), ("What is 15 percent of 80", "Percent"), ("Square root of 144", "Roots"))
older(SEARCH, ("Search for black holes", "Google"), ("Ask Claude", "Say your question next. It is copied, and Claude opens to paste it"),
      ("Open YouTube", "And Gmail, GitHub, Netflix, WhatsApp, Reddit and more"), ("Close YouTube", "Closes that tab"))
older(APPS, ("Open the game", "The one you chose under System"), ("Close the game", "Asks it to close"))
WHISPER = r"(?:whisper(?:ing|ed)?|wisper|whispers|silent) ?(?:mode|mod|mood)"


@skill("Bob himself", "Whisper mode", "No voice and no beeps: he does everything and only writes",
       rf"(?:(?:turn|switch) on |start |enter |go (?:in)?to |activate |enable )?(?:the )?{WHISPER}(?: on)?|(?:turn|switch) {WHISPER} on|go silent")
def whisper_on(found):
    import jobs
    if jobs.on_whisper:
        jobs.on_whisper(True)
    return "Whisper mode is on. I only write now."


@skill("Bob himself", "Whisper mode off", "He talks again",
       rf"(?:the )?{WHISPER} off|(?:(?:turn|switch) off|stop|exit|leave|end|deactivate|disable) (?:the )?{WHISPER}|(?:turn|switch) {WHISPER} off|normal mode")
def whisper_off(found):
    import jobs
    jobs.run("talk again")
    return random.choice(jobs.YES)


older("Bob himself", ("Quit Bob", "Bob closes completely. Or press Ctrl + Alt + B"), ("Good night", "The same, before bed"), ("Prayer times", "Today, for your city. Choose it under System"), ("Shut up", "Works on, without talking"), ("Talk again", "And back"),
      ("Open YouTube and then take a screenshot", "Several jobs in one sentence"))

SILENT = {WINDOWS, WEB, KEYBOARD, PAGES}
VOICED = [s for s in SKILLS if s.group not in SILENT]
FIRST = sorted((s for s in SKILLS if s.does), key=lambda s: not s.say.startswith("Whisper"))  # "go into whisper mode" is no folder


def known(command):
    # Is this surely an English command? Then nobody needs to ask the Bangla ear.
    import jobs
    return bool(command) and (command in jobs.KNOWN or any(one.pattern.fullmatch(command) for one in FIRST) or bool(re.match(
        r"(?:play|search|look up|remind me|add|what|who|how|volume|set a|take a|get|pause|resume|stop|shut up|talk again|"
        r"(?:open|close|launch|start) (?:the |my )?[a-z]{3,})\b", command)))


def run(command):
    # What Bob says, or None if it is not one of these
    for one in FIRST:
        found = one.pattern.fullmatch(command)
        if found:
            answer = one.does(found)
            if answer is not None:
                return quietly(one, command, answer)
    return None


def _sayings():
    # The lines without words of your own in them. Nothing that could do harm when he only misheard you.
    for one in FIRST:
        words = one.say.lower()
        found = one.pattern.fullmatch(words)
        if one.group not in (POWER, KEYBOARD) and not words.startswith("close") and found and not any(found.groups()):
            yield words, one, found


def sayings():
    # Every command without words of your own in it, also the dangerous ones: words.py asks before it does those
    import jobs
    for one in FIRST:
        found = one.pattern.fullmatch(jobs.clean(one.say))
        if found and (not any(found.groups()) or one.say in ("Scroll down", "Make the screen darker")):
            yield one.say.lower()


# Commands that take whatever you say after them, so they can take a sentence that was meant for another one
LOOSE = {"Go into photos", "Open the folder photos", "Open the file report", "Find files called budget", "Run Spotify", "Switch to Chrome", "Brightness 60",
         "Type good morning", "Say good evening everyone", "What is 5 miles in kilometers", "Close Notepad", "Open the screenshots folder"}
EXACT = [s for s in FIRST if s.say not in LOOSE]
FIRST.sort(key=lambda s: s.say in LOOSE)


def exact(command):
    return any(one.pattern.fullmatch(command) for one in EXACT)


def nearly(command):
    # "minimize dis" -> "minimise this", or None
    squeezed = command.replace(" ", "")
    best = max(((SequenceMatcher(None, squeezed, words.replace(" ", "")).ratio(), n, one, found)
                for n, (words, one, found) in enumerate(_sayings())), default=None, key=lambda x: x[0])
    if best and best[0] >= 0.84 and len(squeezed) > 5:
        return quietly(best[2], best[2].say, best[2].does(best[3]))
    return None


def warm_up():
    try:
        pc.learn_apps()
    except Exception as error:
        print("Could not read the Start menu:", error)
