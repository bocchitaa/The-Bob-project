# BOB's easy jobs (step 3): screenshot, volume, game, LeetCode, maths.

import codecs
import json
import os
import random
import re
import subprocess
import threading
import time
import webbrowser
from difflib import SequenceMatcher
import zlib
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

import paths
import skills
import words
import tasks

# Put your game's full path between the quotes.
# Example: r"C:\Games\MyGame\game.exe"
GAME_PATH = r""
BROWSER = "windows"         # the one Windows uses, or "brave" or "edge". The Bangla commands always use Edge. The settings window changes these.
VIDEO = "full"              # how a video opens: "full" (a maximised window), "window" or "corner"

SHOT_FOLDER = Path.home() / "Pictures" / "BOB"
waiting_for_claude = False  # True after "get Claude here"
quiet = False               # True after "shut up"
pip = False                 # True while the video is picture in picture
corner = "bottom right"     # where the small video sits

# Add your own lines here: "spoken words": "website"
SITES = {
    "youtube": "https://youtube.com",
    "you tube": "https://youtube.com",
    "you too": "https://youtube.com",  # how the ear sometimes hears YouTube
    "google": "https://google.com",
    "gmail": "https://mail.google.com",
    "facebook": "https://facebook.com",
    "github": "https://github.com",
    "git hub": "https://github.com",
    "discord": "https://discord.com/app",
    "chatgpt": "https://chatgpt.com", "chat gpt": "https://chatgpt.com", "claude": "https://claude.ai",
    "whatsapp": "https://web.whatsapp.com", "whats app": "https://web.whatsapp.com",
    "instagram": "https://instagram.com", "reddit": "https://reddit.com", "twitter": "https://x.com",
    "netflix": "https://netflix.com", "twitch": "https://twitch.tv", "amazon": "https://amazon.com",
    "wikipedia": "https://wikipedia.org", "linkedin": "https://linkedin.com", "linked in": "https://linkedin.com",
    "pinterest": "https://pinterest.com", "google maps": "https://maps.google.com", "maps": "https://maps.google.com",
    "google drive": "https://drive.google.com", "google docs": "https://docs.google.com",
    "google sheets": "https://sheets.google.com", "google calendar": "https://calendar.google.com",
    "google translate": "https://translate.google.com", "stack overflow": "https://stackoverflow.com",
    "overleaf": "https://overleaf.com", "kaggle": "https://kaggle.com", "google colab": "https://colab.research.google.com",
}

# What BOB says. A line is heard if the folder voice has a sound named after its words. [Words in brackets] only say how it was said.
READY = "[pause] Your Bob is ready for bobbing, sir."
BAKING = "[pause] Bob is ready for baking, sir."
COOK = "[clears throat] You say, I cook, you eat."
MIDDAY = "[pause] What are you trying to do midday, sir?"
EVENING = "[pause] I hope you had a good day, sir."
YES = ("Yes?", "Yes, sir?", "I'm listening.")
DONE = ("Done.", "Got it.", "That's done, sir.")
ON_IT = ("On it.", "Sure.", "[pause] Right away, sir.")
PLAYING = ("Playing it now.", "[pause] Coming right up, sir.")
SHOT = "Screenshot taken."
SHOT_OPEN = "Here it is."
NO_SHOT = "There is no screenshot yet."
STOPPED = "Stopped."
ASK = "[pause] What do you want to ask?"
NEVER_MIND = "Alright."
PASTE = "It's copied. Paste it and press enter."
FAILED = "[clears throat] That didn't work, sorry."
UNKNOWN = "[pause] Sorry, say that again?"
NO_GAME = "I don't have your game's location yet."
NO_VOLUME = "What volume would you like, sir?"
NO_BRAVE = "Nothing is playing in the browser."
GOOD_NIGHT = "Good night, sir."
GOODBYE = "Goodbye, sir."
SOUND_BACK = "The sound is back."
NO_NUMBERS = "I didn't catch the numbers."
BY_ZERO = "It's not possible for me, sir."
CLOSED = "Closed."
NOT_OPEN = "[pause] I can't see that one open, sir."
CANT_CLOSE = "[pause] I can't close that one, sir."
NO_VIDEO = "Nothing of mine is playing, sir."
PIP_ON = "Picture in picture."
PIP_OFF = "Picture in picture off."
MOVED = "Moved."
LENS = "Google Lens is looking at it, sir."
ALL_REPLIES = (READY, BAKING, COOK, MIDDAY, EVENING, *YES, *DONE, *ON_IT, *PLAYING,
               SHOT, SHOT_OPEN, NO_SHOT, STOPPED, ASK, NEVER_MIND, PASTE, FAILED,
               UNKNOWN, NO_GAME, NO_VOLUME, NO_BRAVE, GOOD_NIGHT, GOODBYE, SOUND_BACK, NO_NUMBERS, BY_ZERO,
               CLOSED, NOT_OPEN, CANT_CLOSE, NO_VIDEO, PIP_ON, PIP_OFF, MOVED, LENS, tasks.REMINDER, *tasks.FIXED, *skills.FIXED)

# The subfolders of the folder voice: (when he plays what is in there, the lines it is for)
KINDS = {
    "Greetings": ("when he starts", (READY, BAKING, COOK, MIDDAY, EVENING)),
    "When you call him": ("when you only say his name", (*YES, ASK)),
    "Doing a task": ("when he starts on something you asked for", (*ON_IT, *PLAYING, LENS)),
    "Done": ("when something is done", (
        *DONE, SHOT, STOPPED, NEVER_MIND, PASTE, SOUND_BACK, CLOSED, PIP_ON, PIP_OFF, MOVED, skills.MADE, skills.NOTED, skills.FORGOTTEN, skills.STARTED,
        tasks.ADDED, tasks.CROSSED, tasks.CLEARED, tasks.CANCELLED, tasks.TIMER_ON, tasks.WILL_REMIND)),
    "Did not understand": ("when you should say it again", (UNKNOWN, NO_VOLUME, NO_NUMBERS, tasks.NO_TIME)),
    "Did not work": ("when he can not do it or can not find it", (
        FAILED, NO_SHOT, NO_GAME, NO_BRAVE, BY_ZERO, NOT_OPEN, CANT_CLOSE, NO_VIDEO, tasks.NOT_THERE, skills.NO_FOLDER, skills.NO_FILE, skills.NO_APP,
        skills.NO_WINDOW, skills.NOT_HERE, skills.TOP, skills.THERE, skills.NO_NOTES, skills.NOTHING_TO_STOP, skills.NOT_STARTED, skills.OFFLINE,
        skills.NOTHING_COPIED, tasks.EMPTY, tasks.NO_REMINDERS)),
    "Time is up": ("when a timer is over or a reminder is due", (tasks.TIME_UP, tasks.REMINDER)),
    "Goodbye": ("when you quit him, say good night or shut down the PC", (GOODBYE, GOOD_NIGHT, skills.IN_A_MINUTE)),
    "Here it is": ("when he shows you an answer, like the time", (SHOT_OPEN, skills.ONLINE, skills.SHOWN)),
}


def kind_of(text):
    return next((kind for kind, (_, lines) in KINDS.items() if text in lines), "")


# You see for yourself that these are done: in whisper mode he does not come up for them
PLAIN = (*DONE, *ON_IT, *PLAYING, SHOT, SHOT_OPEN, STOPPED, NEVER_MIND, CLOSED, PIP_ON, PIP_OFF, MOVED, LENS)


# (what BOB says when you turn him on, from which hour, until which hour)
GREETINGS = ((COOK, 0, 24), (READY, 0, 24), (BAKING, 5, 17), (MIDDAY, 11, 14), (EVENING, 17, 22))
GREETED_FILE = paths.DATA / "greeted.txt"  # the greetings already used, the latest one last


def greeting(hour):
    # They take turns: the one not heard for the longest time comes next
    try:
        used = GREETED_FILE.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        used = []
    lines = [line for line, start, end in GREETINGS if start <= hour < end]
    line = min(lines, key=lambda one: used.index(one) if one in used else -1)
    used = [one for one in used if one != line] + [line]
    try:
        GREETED_FILE.write_text("\n".join(used), encoding="utf-8")
    except OSError as error:
        print("Could not remember the greeting:", error)
    return line


ONES = ("zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen").split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def to_number(words):
    # "one hundred and twenty five" -> 125, or None if not a number
    total = 0
    part = 0
    found = False
    before = ""  # the kind of the last number word
    words = re.sub(r"\ba (?=hundred\b|thousand\b)", "one ", words)
    for word in words.split():
        if word == "and":
            continue
        kind = ("digit" if word[0].isdigit() else "tens" if word in TENS
                else "one" if word in ONES else "")
        small = kind == "one" and ONES.index(word) < 10
        # "two three" or "nineteen ninety" is not one number
        if kind and before and not (before == "tens" and small):
            return None
        before = kind
        if re.fullmatch(r"\d+(\.\d+)?", word):
            part += float(word) if "." in word else int(word)
        elif word in ONES:
            part += ONES.index(word)
        elif word in TENS:
            part += (TENS.index(word) + 2) * 10
        elif word == "hundred":
            part = max(part, 1) * 100
        elif word == "thousand":
            total += max(part, 1) * 1000
            part = 0
        else:
            return None
        found = True
    return total + part if found else None


def screenshot():
    from PIL import ImageGrab
    SHOT_FOLDER.mkdir(parents=True, exist_ok=True)
    path = SHOT_FOLDER / time.strftime("shot_%Y%m%d_%H%M%S.png")
    ImageGrab.grab(all_screens=True).save(path, compress_level=1)  # quicker save
    return SHOT


def open_screenshot():
    shots = sorted(SHOT_FOLDER.glob("shot_*.png"))  # names are dates, newest last
    if not shots:
        return NO_SHOT
    os.startfile(shots[-1])
    return SHOT_OPEN


def set_volume(command):
    from pycaw.pycaw import AudioUtilities
    number_words = (*ONES, *TENS, "hundred")
    after = command.split("volume", 1)[1].split() or command.split()
    level = to_number(" ".join(w for w in after if w in number_words or w.isdigit()))

    brave = []
    if re.search(r"\b(brave|browser|edge|chrome|firefox)\b", command):
        brave = [s.SimpleAudioVolume for s in AudioUtilities.GetAllSessions()
                 if s.Process and s.Process.name().lower() in BROWSERS]
        if not brave:
            return NO_BRAVE
        now = brave[0].GetMasterVolume()
    else:
        speakers = AudioUtilities.GetSpeakers().EndpointVolume
        now = speakers.GetMasterVolumeLevelScalar()

    words = command.split()
    up = any(w in words for w in ("up", "increase", "raise"))
    down = any(w in words for w in ("down", "decrease", "lower"))
    if level is None:
        if up:
            level = min(100, now * 100 + 10)
        elif down:
            level = max(0, now * 100 - 10)
    elif "by" in words and (up or down):
        level = max(0, min(100, now * 100 + (level if up else -level)))
    if level is None or level > 100:
        return NO_VOLUME

    if brave:
        for volume in brave:
            volume.SetMasterVolume(level / 100, None)
    else:
        speakers.SetMasterVolumeLevelScalar(level / 100, None)
    return random.choice(DONE)


WHERE = {"edge": "Microsoft/Edge/Application/msedge.exe", "brave": "BraveSoftware/Brave-Browser/Application/brave.exe"}


def windows_browser():
    # The program that Windows opens web pages with, or None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as key:
            kind = winreg.QueryValueEx(key, "ProgId")[0]
        command = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, kind + r"\shell\open\command")
        exe = re.match(r'"([^"]+\.exe)"|(\S+\.exe)', command, re.IGNORECASE)
        exe = exe and (exe[1] or exe[2])
        return exe if exe and os.path.isfile(exe) else None
    except (ImportError, OSError):
        return None


def find_browser(first=None, video=False):
    # This one, or the one you chose, or the one of Windows. A video needs a window without tabs: only Brave and Edge are asked for that
    usual = windows_browser()
    places = {usual and Path(usual).name.lower(): usual}
    for name in WHERE:
        for place in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            exe = Path(os.environ.get(place) or "nowhere") / WHERE[name]
            if exe.is_file():
                places[name] = str(exe)
                break
    chosen = places.get(first or BROWSER)
    if chosen:
        return chosen
    if usual and (not video or Path(usual).name.lower() in ("brave.exe", "msedge.exe")):
        return usual
    return places.get("edge") or places.get("brave")


def open_page(url, full=False, browser=None):
    exe = find_browser(browser)
    if not exe:
        webbrowser.open(url)  # none was found: Windows may know better
    elif not full:
        subprocess.Popen([exe, url])
    else:
        before = browser_windows()
        subprocess.Popen([exe, "--new-window", url])
        threading.Thread(target=fill_screen, args=(before,), daemon=True).start()


def new_window(before):
    # The browser window that was not there before, or None
    for _ in range(60):
        new = browser_windows() - before
        if new:
            return new.pop()
        time.sleep(0.15)
    return None


def fill_screen(before):
    # The window that has just come is maximised: an ordinary big window, with its title bar and your bar still there
    window = new_window(before)
    if window:
        user32().ShowWindow(window, 3)


def quiet_popen(command):
    # Starts a program without taking the keyboard or the screen from what you are doing
    if os.name != "nt":
        return subprocess.Popen(command)
    import ctypes
    user = user32()
    front = user.GetForegroundWindow()
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 4  # show, but do not activate
    started = subprocess.Popen(command, startupinfo=info)

    def give_back():
        for _ in range(20):  # if the window grabs the screen anyway, give it back
            time.sleep(0.15)
            if front and user.GetForegroundWindow() != front:
                user.SetForegroundWindow(front)
    threading.Thread(target=give_back, daemon=True).start()
    return started


def open_behind(url):
    # Opens a page in the browser behind your own window
    exe = find_browser()
    if exe:
        quiet_popen([exe, url])
    else:
        webbrowser.open(url, autoraise=False)


# A page that hands the picture to Google Lens, the same as dropping it there yourself
LENS_PAGE = """<!doctype html><meta charset="utf-8"><title>Bob is searching</title>
<body style="font:18px Segoe UI,sans-serif;background:#eaf2ff;color:#0b2a66;padding:40px">Bob is sending the picture to Google Lens...
<form id="f" method="post" enctype="multipart/form-data" action="https://lens.google.com/v3/upload?ep=ccm&s=&st=TIME">
<input id="i" type="file" name="encoded_image" hidden></form><script>
const raw=atob("PICTURE"),bytes=Uint8Array.from(raw,c=>c.charCodeAt(0)),box=new DataTransfer();
box.items.add(new File([bytes],"screen.jpg",{type:"image/jpeg"}));
document.getElementById("i").files=box.files;document.getElementById("f").submit();
</script>"""


def search_picture(last=False):
    # Searches the web for what is on the screen, or for the last screenshot
    import base64
    import io
    from PIL import Image, ImageGrab
    if last:
        shots = sorted(SHOT_FOLDER.glob("shot_*.png"))
        if not shots:
            return NO_SHOT
        picture = Image.open(shots[-1])
    else:
        picture = ImageGrab.grab()  # the main screen
    picture = picture.convert("RGB")
    picture.thumbnail((1600, 1600))
    data = io.BytesIO()
    picture.save(data, "JPEG", quality=85)
    page = paths.DATA / "lens.html"
    page.write_text(LENS_PAGE.replace("TIME", str(int(time.time() * 1000)))
                    .replace("PICTURE", base64.b64encode(data.getvalue()).decode()), encoding="utf-8")
    open_behind(page.as_uri())
    # the page holds your screen, so it does not stay on the disk
    timer = threading.Timer(60, lambda: page.unlink(missing_ok=True))
    timer.daemon = True
    timer.start()
    return LENS


PLAYER_PROFILE = paths.DATA / "player_profile"  # BOB's own browser window
player = None
player_handles = set()       # its windows, also when another browser process owns them
player_lock = threading.Lock()


def browser_windows():
    return {w for w, title, pid, program in windows() if Path(program).name.lower() in ("brave.exe", "msedge.exe")}


def playing_a_game():
    # Something that is not a browser fills the whole screen
    if os.name != "nt":
        return False
    import ui
    front = user32().GetForegroundWindow()
    program = next((Path(p).name.lower() for w, t, pid, p in windows() if w == front), "")
    return program not in BROWSERS and ui.full_screen_app()


SIZES = {"full": ["--start-maximized"], "window": ["--window-size=1120,700", "--window-position=120,80"],
         "corner": ["--window-size=420,300", "--window-position=20,20"]}


def open_player(url, how=None, browser=None):
    # A browser window of BOB's own. Over a game it is always the small one, so it never takes your screen there.
    global player, pip
    how = how or VIDEO
    if pip or playing_a_game():
        how = "corner"
    pip = how == "corner"
    exe = find_browser(browser, video=True)
    if not exe:
        webbrowser.open(url, autoraise=False)
        return
    with player_lock:
        stop_music()
        before = browser_windows()
        player = (quiet_popen if how == "corner" else subprocess.Popen)(
            [exe, f"--app={url}", f"--user-data-dir={PLAYER_PROFILE}{'_edge' if 'msedge' in exe.lower() else ''}", "--no-first-run",
             "--no-default-browser-check", *SIZES[how],
             "--autoplay-policy=no-user-gesture-required"])
        if os.name != "nt":
            return
        # The browser may hand the page to a process that was already there and end the new one.
        # So the window itself is remembered, not only the process.
        for _ in range(40):
            new = browser_windows() - before
            if new:
                player_handles.update(new)
                break
            time.sleep(0.15)
        if pip:
            place_player()
            threading.Thread(target=stay_on_top, args=(player,), daemon=True).start()
        elif how == "full":
            for window in player_handles:  # a new profile does not always listen to --start-maximized
                user32().ShowWindow(window, 3)


def stay_on_top(mine):
    # Games put themselves on top again and again, so this does too. Exclusive full screen still covers it.
    from ctypes import wintypes
    while pip and player is mine and (found := player_windows()):
        for window in found:
            user32().SetWindowPos(window, wintypes.HWND(-1), 0, 0, 0, 0, 0x13)
        time.sleep(1)


def stop_music():
    global player
    for window in player_windows():
        user32().PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE, the same as clicking its X
    if player and player.poll() is None:
        try:
            if os.name != "nt":
                player.terminate()
            player.wait(3)  # a new video must not meet the old one on its way out
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(player.pid)],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                player.kill()
    player = None
    player_handles.clear()


def press_play_pause():
    import ctypes
    ctypes.windll.user32.keybd_event(0xB3, 0, 0, 0)  # the keyboard's play/pause key
    ctypes.windll.user32.keybd_event(0xB3, 0, 2, 0)


# ---- closing things and picture in picture ----

BROWSERS = ("brave.exe", "chrome.exe", "msedge.exe", "firefox.exe")
# what you say -> words that are in that page's title
TITLES = {"youtube": "youtube", "you tube": "youtube", "you too": "youtube",
          "google": "google", "gmail": "gmail", "facebook": "facebook",
          "github": "github", "git hub": "github", "discord": "discord",
          "leetcode": "leetcode", "leet code": "leetcode", "lead code": "leetcode",
          "claude": "claude", "cloud": "claude", "search": "google search"}


def user32():
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL("user32")
    hwnd = wintypes.HWND
    user.GetForegroundWindow.restype = hwnd
    for name in ("IsWindowVisible", "IsIconic", "SetForegroundWindow", "GetWindowTextLengthW"):
        getattr(user, name).argtypes = [hwnd]
    user.GetWindowTextW.argtypes = [hwnd, wintypes.LPWSTR, ctypes.c_int]
    user.GetWindowThreadProcessId.argtypes = [hwnd, ctypes.POINTER(wintypes.DWORD)]
    user.ShowWindow.argtypes = [hwnd, ctypes.c_int]
    user.PostMessageW.argtypes = [hwnd, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.SetWindowPos.argtypes = [hwnd, hwnd, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, wintypes.UINT]
    return user


def program_of(pid):
    # The full path of a running program, or "" if Windows will not tell
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32")
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return ""
    path = ctypes.create_unicode_buffer(1024)
    size = wintypes.DWORD(len(path))
    found = kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
    kernel.CloseHandle(handle)
    return path.value if found else ""


def windows():
    # Every window you can see: (window, title, process number, program path)
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes
    user = user32()
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(window, extra):
        length = user.GetWindowTextLengthW(window)
        if length and user.IsWindowVisible(window):
            title = ctypes.create_unicode_buffer(length + 1)
            user.GetWindowTextW(window, title, length + 1)
            pid = wintypes.DWORD()
            user.GetWindowThreadProcessId(window, ctypes.byref(pid))
            found.append((window, title.value, pid.value, program_of(pid.value)))
        return True

    user.EnumWindows(each, 0)
    return found


def key(code, up=False):
    import ctypes
    ctypes.windll.user32.keybd_event(code, 0, 2 if up else 0, 0)


def bring_forward(window):
    # True only if that window really is in front afterwards
    user = user32()
    if user.IsIconic(window):
        user.ShowWindow(window, 9)  # un-minimise
    key(0x12)  # holding Alt lets a background program change windows
    user.SetForegroundWindow(window)
    key(0x12, up=True)
    time.sleep(0.15)
    return user.GetForegroundWindow() == window


def close_tab(word):
    # Ctrl+W, sent only to a browser window whose front tab has that word
    matches = [w for w, title, pid, program in windows()
               if Path(program).name.lower() in BROWSERS and word in title.lower()]
    if not matches:
        return False
    before = user32().GetForegroundWindow()
    closed = False
    for window in matches:
        if bring_forward(window):  # never send the keys to the wrong window
            key(0x11)
            key(0x57)
            key(0x57, up=True)
            key(0x11, up=True)
            time.sleep(0.2)
            closed = True
    if before and before not in matches:
        bring_forward(before)  # back to your game
    return closed


def close_windows(wanted):
    # Asks matching windows to close, the same as clicking their X
    matches = [w for w, title, pid, program in windows() if wanted(title, program)]
    for window in matches:
        user32().PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
    return bool(matches)


def close(name):
    name = re.sub(r"^(the|my|that|this) ", "", name)
    name = re.sub(r"( (tab|window|app|page|website))+$", "", name)
    if name in ("music", "song", "video", "player", "youtube video"):
        stop_music()
        return STOPPED
    if name in ("calculator", "calc"):
        closed = close_windows(lambda title, program: title == "Calculator")
    elif name in ("screenshot", "screen shot", "photo", "photos"):
        closed = close_windows(
            lambda title, program: "shot_" in title or title == "Photos")
    elif name == "game":
        if not GAME_PATH:
            return NO_GAME
        game = os.path.normcase(os.path.abspath(GAME_PATH))
        closed = close_windows(
            lambda title, program: bool(program) and os.path.normcase(program) == game)
    else:
        word = TITLES.get(name) or (name if name in SITES else None)
        if not word:
            return skills.close_app(name)  # any open app
        playing = word == "youtube" and bool(player_windows())
        if playing:
            stop_music()
            time.sleep(0.5)  # let BOB's own window go first
        closed = close_tab(word) or playing or skills.close_app(name) == CLOSED
    return CLOSED if closed else NOT_OPEN


def player_windows():
    alive = player is not None and player.poll() is None
    if not alive and not player_handles:
        return []
    return [w for w, title, pid, program in windows()
            if w in player_handles or (alive and pid == player.pid)]


def spot(area, width, height, where, gap=16):
    # The top left point of a window that sits in that corner of (left, top, right, bottom)
    left, top, right, bottom = area
    x = left + gap if "left" in where else right - width - gap
    y = top + gap if "top" in where else bottom - height - gap
    return x, y


def place_player():
    # pip: small, in its corner, above everything. Otherwise an ordinary window again.
    found = []
    for _ in range(20):  # a new window takes a moment to appear
        found = player_windows()
        if found:
            break
        time.sleep(0.15)
    if not found:
        return False
    import ctypes
    from ctypes import wintypes
    user = user32()
    area = wintypes.RECT()
    user.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0)  # screen without the taskbar
    width, height = 420, 300
    x, y = spot((area.left, area.top, area.right, area.bottom), width, height, corner)
    for window in found:
        if pip:  # -1 = stay on top; 0x10 = do not take the keyboard from your game
            user.ShowWindow(window, 4)
            user.SetWindowPos(window, wintypes.HWND(-1), x, y, width, height, 0x10)
        else:  # -2 = not on top; 0x13 = keep size and place, do not take the keyboard
            user.SetWindowPos(window, wintypes.HWND(-2), 0, 0, 0, 0, 0x13)
    return True


def picture_in_picture(on):
    global pip
    if not player_windows():
        return NO_VIDEO
    before, pip = pip, on
    if not place_player():
        pip = before
        return NO_VIDEO
    if on:
        threading.Thread(target=stay_on_top, args=(player,), daemon=True).start()
    return PIP_ON if on else PIP_OFF


def which_corner(text):
    # "the upper left corner" -> "top left"; what you leave out stays as it is
    high = "top" if re.search(r"\b(top|upper|up)\b", text) else "bottom" if re.search(r"\b(bottom|lower|down)\b", text) else ""
    side = "left" if re.search(r"\bleft\b", text) else "right" if re.search(r"\bright\b", text) else ""
    if not high and not side:
        return None
    was_high, was_side = corner.split()
    return f"{high or was_high} {side or was_side}"


def move_video(text):
    global corner, pip
    where = which_corner(text)
    if not where:
        return UNKNOWN
    if not player_windows():
        return NO_VIDEO
    corner, pip = where, True
    return MOVED if place_player() else NO_VIDEO


def open_game():
    if not os.path.isfile(GAME_PATH):
        return NO_GAME
    subprocess.Popen([GAME_PATH], cwd=os.path.dirname(GAME_PATH))
    return random.choice(ON_IT)


CALCULATOR_KEYS = {**{str(n): 0x30 + n for n in range(10)}, "+": 0x6B, "-": 0x6D, "*": 0x6A, "/": 0x6F, ".": 0x6E}


from_afar = False            # True while he works for the phone


def on_calculator(sum_text):
    # Opens the calculator and types the sum there, so you see it. None if that does not work: then Bob shows the answer.
    if from_afar or len(sum_text) > 40:
        return None
    if os.name != "nt" or not set(sum_text) <= {*CALCULATOR_KEYS, "@"} or not re.match(r"\d", sum_text):
        return None
    find = lambda: next((w for w, title, pid, program in windows() if title == "Calculator"), None)
    window = find()
    if not window:
        subprocess.Popen("calc.exe")
        for _ in range(40):
            time.sleep(0.15)
            window = find()
            if window:
                time.sleep(0.6)  # it is still drawing itself
                break
    if not window or not bring_forward(window):  # never type into another program
        return None
    mixed = re.search(r"[+-]", sum_text) and re.search(r"[*/]", sum_text)
    if mixed:  # the plain calculator does not know that times comes before plus, the scientific one does
        key(0x12); key(0x32); key(0x32, up=True); key(0x12, up=True)
        time.sleep(0.6)
    for sign in [None, *sum_text, "="]:
        if user32().GetForegroundWindow() != window:
            return None
        code = 0x1B if sign is None else 0x0D if sign == "=" else 0x32 if sign == "@" else CALCULATOR_KEYS[sign]
        if sign == "@":
            key(0x10)  # Shift + 2 is the square root there
        key(code)
        key(code, up=True)
        if sign == "@":
            key(0x10, up=True)
            break  # it shows the answer at once
        time.sleep(0.03)
    return SHOT_OPEN


def maths(command):
    text = command
    starters = ("calculate ", "what is ", "what's ", "how much is ", "solve ", "tell me ")
    asked = text.startswith(starters)
    for start in starters:
        text = text.removeprefix(start)

    # "add five and seven" style
    for start, joiner, sign in (("add ", " and ", " plus "), ("multiply ", " by ", " times ")):
        if text.startswith(start) and joiner in text.removeprefix(start):
            left, right = text.removeprefix(start).rsplit(joiner, 1)
            text = left + sign + right

    if text.startswith("square root of "):
        n = to_number(text.removeprefix("square root of "))
        if n is not None:
            return on_calculator(f"{n:g}@") or f"{n ** 0.5:.10g}"
    if " percent of " in text:
        a, b = (to_number(x) for x in text.split(" percent of ", 1))
        if a is not None and b is not None:
            return on_calculator(f"{a:g}*{b:g}/100") or f"{a * b / 100:.10g}"

    signs = {"plus": "+", "minus": "-", "times": "*", "multiplied by": "*",
             "into": "*", "divided by": "/"}
    text = text.replace(" squared", " times itself")
    pieces = re.split(r"\b(plus|minus|times|multiplied by|into|divided by)\b", text)
    sum_text = ""
    last = None
    for piece in pieces:
        piece = piece.strip()
        if piece in signs:
            sum_text += signs[piece]
            continue
        number = last if piece == "itself" else to_number(piece)
        if number is None:
            return NO_NUMBERS if asked and len(pieces) > 1 else None
        sum_text += str(number)
        last = number
    if len(pieces) == 1:
        return None
    try:
        answer = f"{eval(sum_text):.10g}"  # safe: only our numbers and signs
    except ZeroDivisionError:
        return BY_ZERO
    return on_calculator(sum_text) or answer


PIP_WORDS = r"(?:picture (?:in|and|an) picture|pip|p i p|a small window|the corner|a corner)"


def play(words):
    # Answers right away and finds the video in the background
    global pip, corner
    how = None
    size = re.fullmatch(r"(.+?)(?: (?:in|on))?(?: a| the)? (full ?screen|normal window|big window|window)(?: mode)?", words)
    if size:
        words, how = size[1], "full" if size[2].startswith("full") else "window"
    pip = False  # each video starts the way you chose, unless you say otherwise
    # "... in picture in picture, top left" in the same sentence
    small = re.fullmatch(rf"(.+?) (?:in|on|as|with|and) (?:a |the )?{PIP_WORDS}(?: mode)?(?P<where>(?: (?:in|on|at|to))?(?: the)?"
                         r"(?: (?:top|upper|bottom|lower))?(?: (?:left|right))?(?: corner)?)?", words)
    if small:
        words = small[1]
        corner = which_corner(small["where"] or "") or corner
        pip = True
    elif re.search(r" in the (top|upper|bottom|lower) (left|right)( corner)?$", words):
        words, where = words.rsplit(" in the ", 1)
        corner, pip = which_corner(where), True
    words = re.sub(r"( (on|in) (youtube|you tube|spotify|the background|background))+$", "", words)
    threading.Thread(target=open_video, args=(words, how)).start()
    return random.choice(PLAYING)


def first_video(page):
    # The first real search result on the page (adverts are skipped).
    # None if there is none, or it has not completely arrived yet.
    start = re.search(r"ytInitialData\s*=\s*", page)
    if not start:
        return None
    for found in re.compile(r'"videoRenderer"\s*:\s*').finditer(page, start.end()):
        try:
            video = json.JSONDecoder().raw_decode(page, found.end())[0]
        except ValueError:
            return None  # only half of it is here so far
        if isinstance(video, dict) and "videoId" in video:
            return video
    return None


def find_video(url):
    # Reads the results page piece by piece and stops at the first video
    request = Request(url, headers={"User-Agent": "Mozilla/5.0",
                                    "Accept-Language": "en-US,en;q=0.9",
                                    "Accept-Encoding": "gzip"})  # smaller download
    with urlopen(request, timeout=8) as reply:
        unzip = None
        if reply.headers.get("Content-Encoding") == "gzip":
            unzip = zlib.decompressobj(16 + zlib.MAX_WBITS)
        to_text = codecs.getincrementaldecoder("utf-8")("ignore")
        page = ""
        while piece := reply.read1(65536):
            page += to_text.decode(unzip.decompress(piece) if unzip else piece)
            video = first_video(page)
            if video:
                return video
    return None


def open_video(words, how=None, browser=None):
    url = "https://www.youtube.com/results?search_query=" + quote_plus(words)
    try:
        video = find_video(url)
        if video:
            url = "https://www.youtube.com/watch?v=" + video["videoId"]
            print("Video:", video.get("title", {}).get("runs", [{}])[0].get("text", ""))
    except Exception as error:
        print("Could not pick a video:", error)
    open_player(url, how, browser)


def search(command):
    if command in ("play game", "play the game", "play my game"):
        return open_game()
    for start in ("play the song ", "play song ", "play the video ", "play video ", "play ",
                  "search this song ", "search the song ", "search song "):
        if command.startswith(start):
            return play(command.removeprefix(start))
    if re.fullmatch(r"(?:(?:take|get) (?:a )?screen ?shot(?: of this)? and (?:then )?)?(?:google |lens )?"
                    r"(?:search|look up|find|google|lens)(?: for| up)?(?: it| this| that|(?: the| my| this| that)?(?: last)?"
                    r" (?:screen ?shot|screen|picture))(?: (?:up|online|on google|with google|with lens|on the internet|on the web))*",
                    command):
        return search_picture(last="last" in command)
    for start in ("look up ", "get me info on ", "get me info about ", "search for ", "search "):
        if command.startswith(start):
            words = command.removeprefix(start)
            open_page("https://www.google.com/search?q=" + quote_plus(words))
            return random.choice(ON_IT)
    return None


def ask_claude(question):
    # Copies the question. You paste it and press Enter yourself.
    global waiting_for_claude
    import pyperclip
    waiting_for_claude = False
    if not question:
        waiting_for_claude = True
        return UNKNOWN
    if clean(question) in ("cancel", "never mind"):
        return NEVER_MIND
    pyperclip.copy(question)
    open_page("https://claude.ai/new")
    return PASTE


def clean(heard):
    # "Hey Bob, can you open the calculator, please?" -> "open the calculator"
    text = heard.lower().replace("\u2019", "'")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    text = text.replace("%", " percent ").replace("+", " plus ").replace("\u00f7", " divided by ")
    text = re.sub(r"(?<=\d)\s*[x*\u00d7]\s*(?=\d)", " times ", text)
    text = re.sub(r"(?<=\d)\s*/\s*(?=\d)", " divided by ", text)
    text = re.sub(r"(?<=\d)\s*-\s*(?=\d)", " minus ", text)
    text = re.sub(r"(?<!\d)\.|\.(?!\d)|[^a-z0-9'. ]", " ", text)
    text = " ".join(text.split())
    text = re.sub(r"\b(times|plus|minus|divided by) for\b", r"\1 four", text)  # how sums are sometimes heard
    text = re.sub(r"\b(times|plus|minus|divided by) (?:to|too)\b", r"\1 two", text)
    text = re.sub(r"^((hey|ok|okay|bob|please|can you|could you|will you|would you|"
                  r"i want you to|i want to) )+", "", text)
    return re.sub(r"( (please|for me|bob|sir|thank you|thanks))+$", "", text)


# Commands with fixed words. A near miss ("open lead code") is matched to one of these.
KNOWN = ("open calculator", "take a screenshot", "open leetcode", "ask claude", "get claude here",
         "open the game", "volume up", "volume down", "open the screenshot",
         "search my screen", "stop the music", "pause the music", "resume the music",
         *("open " + name for name in SITES))
FREE_TEXT = ("play ", "search ", "look up ", "get me info ", "type ", "write ", "note ", "say ", "translate ", "repeat ")  # never changed


def correct(command):
    command = re.sub(r"^(ray|rave|rey|grave) volume", "brave volume", command)
    if command.startswith(("close ", "quit ", "exit ", "don't ", "do not ")):
        return command
    if re.match(r"stop .*game", command):
        return command
    if command.startswith(FREE_TEXT) or re.search(r"\d|volume \w+ty", command):
        return command
    squeezed = command.replace(" ", "")
    score, best = max((SequenceMatcher(None, squeezed, k.replace(" ", "")).ratio(), k)
                      for k in KNOWN)
    return best if score >= 0.78 else command


VERB = (r"(?:open|close|take|set|start|stop|pause|resume|play|volume|turn|search|add|remind|move|cancel|clear|launch|mute|"
        r"unmute|run|go|show|switch|minimi[sz]e|maximi[sz]e|snap|lock|press|copy|paste|save|scroll|zoom|create|read|tell)")


def run_all(command):
    # Several jobs in one sentence: "open YouTube and then take a screenshot". Gives a list of answers.
    words_of_yours = re.match(r"(?:type|write|note|say|repeat|translate) ", command)  # never cut up what you dictate
    parts = [command] if words_of_yours else re.split(r" (?:and then|then|after that|and after that) ", command)
    if len(parts) == 1 and not command.startswith((*FREE_TEXT, "add ", "remind ")):
        pieces = command.split(" and ")
        one = command.startswith(("take a screenshot and", "take a screen shot and", "open youtube and play",
                                  "open you tube and play"))
        if len(pieces) > 1 and not one and all(re.match(VERB + r"\b", p) for p in pieces):
            parts = pieces
    answers = [run(clean(part)) for part in parts]
    if len(answers) > 1:  # one "Done." is enough
        plain = {*DONE, *ON_IT}
        real = [a for a in answers if a is not None and a not in plain]
        if real or None in answers:
            answers = real + [None] * (None in answers)
        else:
            answers = answers[:1]
    return answers


def bring_sound_back():
    # The PC and the browser, whichever was silent
    from pycaw.pycaw import AudioUtilities
    AudioUtilities.GetSpeakers().EndpointVolume.SetMute(0, None)
    for session in AudioUtilities.GetAllSessions():
        if session.Process and session.Process.name().lower() in BROWSERS:
            session.SimpleAudioVolume.SetMute(0, None)
    return SOUND_BACK


on_quit = None               # ui.py puts "close Bob" here
on_whisper = None            # and "whisper mode on or off" here


# "Quit Bob" closes him completely. Only these exact words, so "close the game" can never do it.
QUIT = re.compile(r"\W*(?:hey |ok |okay )?(?:bob\W+)?(?:(?:quit|close|exit|goodbye|good bye|bye|bye bye|shut down|turn off|switch off)"
                  r"(?: bob| yourself)|(?:bob\W+)(?:quit|exit|goodbye|good bye|bye|bye bye)|go away bob)(?: now| please| sir)?\W*", re.IGNORECASE)

LEAVE = ("goodbye", "good bye", "bye", "bye bye", "quit", "exit", "quit yourself", "close yourself")


def special(command):
    # What the Bangla commands need besides the English ones. None if it is not one of these.
    if command in ("sound back", "no sound", "there is no sound"):
        return bring_sound_back()
    if command == "bangla youtube":
        open_page(SITES["youtube"], True, "edge")
        return random.choice(ON_IT)
    if command == "bangla close browser":
        return close("youtube")
    if command.startswith("news ") and command.split()[-1] in ("tv", "bangladesh"):
        threading.Thread(target=open_video, args=(command.removeprefix("news ") + " live", "full", "edge"), daemon=True).start()
        return random.choice(PLAYING)
    if command == "bangla songs":
        threading.Thread(target=open_video, args=("new bangla songs", "full", "edge"), daemon=True).start()
        return random.choice(PLAYING)
    if command.startswith("bangla site ") and command.split()[-1] in SITES:
        open_page(SITES[command.split()[-1]], True, "edge")
        return random.choice(ON_IT)
    if command in ("prayer times", "prayer time", "namaz times", "namaz time"):
        import prayer
        import settings
        city = prayer.city(settings.load()["city"])
        if not city:
            return "Choose your city in my window first, under System."
        page = paths.DATA / "prayer.html"
        page.write_text(prayer.page(city), encoding="utf-8")
        open_page(page.as_uri(), True, "edge")
        return random.choice(ON_IT)
    if command in ("good night", "goodnight", "good night bob") or command in LEAVE:
        if on_quit:
            threading.Timer(4, on_quit).start()  # after his last words
        return GOODBYE if command in LEAVE else GOOD_NIGHT
    return None


maybe = None                 # what he asked about last: [the commands it could have been], and when
YOURS = ("type ", "write down ", "repeat ")  # what comes after these is never changed
NOT_FOUND = (skills.NO_APP, skills.NO_FOLDER, skills.NO_FILE, skills.NO_WINDOW, NO_VOLUME, None)


def did_you_mean(commands):
    global maybe
    maybe = commands, time.time()
    return f"Did you mean “{commands[0]}”?"


def run(command):
    # The words he knows first, then your own words for the same, then the closest command. If that is not sure, he asks.
    global maybe
    asked, maybe = maybe, None
    if asked and time.time() - asked[1] < 60:
        if re.fullmatch(r"(?:yes|yeah|yep|yup|ya|sure|ok|okay|correct|right|exactly|do it|that one|i did|of course)(?: (?:please|sir|bob|i did|do it|that one|that's right))*", command):
            return _run(clean(asked[0][0]))
        if re.fullmatch(r"(?:no|nope|nah|wrong|not that|never mind|cancel)(?: (?:sir|bob|thanks|thank you|not that(?: one)?|i didn't|the other one))*", command):
            return did_you_mean(asked[0][1:]) if asked[0][1:] else NEVER_MIND
    if not command or waiting_for_claude or command.startswith(YOURS) or skills.exact(command):
        return _run(command)
    yours = words.rewrite(command)
    answer = _run(yours or command)
    if answer in NOT_FOUND:
        sure, ask = words.guess(command)
        if sure:
            return _run(clean(sure))
        if ask:
            return did_you_mean(ask)
    return answer


def _run(command):
    # Gives back what BOB should say, or None if it is not a job he knows
    global waiting_for_claude, quiet
    if not command:
        return None
    if re.fullmatch(r"(shut up|shutup|shut it|be quiet|quiet|stop talking|mute yourself)",
                    command):
        quiet = True
        return ""  # nothing to say
    if re.fullmatch(r"(talk again|you can talk( now)?|speak again|start talking|"
                    r"unmute( yourself)?)", command):
        quiet = False
        if on_whisper:
            on_whisper(False)
        return random.choice(YES)
    answer = special(command) or tasks.run(command)
    if answer:
        return answer
    if re.match(r"(?:move|put|send|place) (?:the |my |that |this )?(?:video|player|music|song|it|picture in picture|pip)\b", command):
        if player_windows() or not re.match(r"\w+ it\b", command):
            return move_video(command)
    site = re.fullmatch(r"(?:open|open up|go to|launch|start|run|show me)(?: the)? (.+?)(?: website| page| site)?", command)
    if site and site[1] in SITES:
        open_page(SITES[site[1]])
        return random.choice(ON_IT)
    answer = skills.run(command)
    if answer is not None:
        return answer
    app = re.fullmatch(r"(?:open|open up|start|start up|fire up)(?: the| my)? (.+?)(?: app)?", command)
    app = app[1] if app and app[1] not in ("game", "screenshot", "screen shot") else None
    if app:
        started = skills.start_any(app, 0.93)  # that very app, before looking for words that sound alike
        if started:
            return started
    before = command
    command = correct(command)
    if command != before:
        app = None
    if re.fullmatch(r"(?:turn on |turn off |stop |close )?(?:pip|p i p)(?: mode)?(?: on| off)?", command):
        command = re.sub(r"\b(pip|p i p)\b", "picture in picture", command)
    if not command.startswith(FREE_TEXT) and re.search(r"picture (in|and|an) picture", command):
        if re.match(r"(don't|do not)\b", command):
            return None
        if which_corner(command):
            return move_video(command)
        off = re.match(r"(close|stop|exit|quit|turn off|remove|disable)\b|.* off$", command)
        return picture_in_picture(False if off else not pip)
    if command in ("ask claude", "ask cloud", "get claude here", "get cloud here", "get clawed here"):
        waiting_for_claude = True
        return ASK
    if re.fullmatch(r"(stop|close)( the)?( music| song| video)?", command):
        stop_music()
        return STOPPED
    if re.fullmatch(r"(pause|resume|continue)( the)?( music| song| video)?", command):
        press_play_pause()
        return random.choice(DONE)
    closing = re.match(r"(?:close|quit|exit) (.+)", command)
    if closing:
        return close(closing.group(1))
    if re.match(r"(close|quit|exit|stop|don't|do not)\b", command):
        return None  # never do the opposite of what you asked
    command = command.replace("music volume", "browser volume")
    command = re.sub(r"^open (youtube|you tube) and ", "", command)
    command = re.sub(r" (on|in) (youtube|you tube)$", "", command)
    if re.fullmatch(r"(open|start|launch)( the| a)? calculator", command):
        subprocess.Popen("calc.exe")
        return random.choice(ON_IT)
    if command.startswith("open "):
        name = command.removeprefix("open ").removeprefix("the ")
        if name in SITES:
            open_page(SITES[name])
            return random.choice(ON_IT)
    found = search(command)  # checked early, so "search volume" still searches
    if found:
        return found
    heard_leetcode = ("leetcode", "leet code", "lead code", "lit code", "elite code")
    if "screenshot" in command or "screen shot" in command:
        if re.match(r"(open|show|see|view)\b", command):
            return open_screenshot()
        return screenshot()
    if "volume" in command:
        return set_volume(command)
    if any(word in command for word in heard_leetcode):
        open_page("https://leetcode.com")
        return random.choice(ON_IT)
    if "open" in command and "game" in command:
        return open_game()
    near = skills.nearly(before)
    if near is not None:
        return near
    if app:
        started = skills.start_any(app, 0.75) or skills.open_folder(app, 0.9)
        return skills.NO_APP if started == skills.NO_FOLDER else started
    answer = maths(command)
    if answer and re.match(r"-?\d", answer):
        return f"It's {answer}."
    return answer
