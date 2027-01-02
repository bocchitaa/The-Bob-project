# Bob's app on your phone. Smooth lets the phone in and checks who it is; here Bob answers it.
# He also has a small form for it: no window, no microphone. Smooth starts that one, and it leaves when it is quiet.
import hashlib
import hmac
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time
from pathlib import Path

import autostart
import bob
import paths
import settings
import tasks

FOLDER = Path(os.environ.get("BOB_PHONE") or Path(os.environ.get("LOCALAPPDATA", paths.DATA)) / "BOB")  # BOB_PHONE is for tests
FILE = FOLDER / "phone.txt"          # the secret keys. Smooth reads them too
CHAT = FOLDER / "phone-chat.txt"     # what Smooth did by itself while Bob was off
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # none that look alike
CODE_LASTS = 10 * 60             # seconds a code can be used
QUIET = 5 * 60                       # seconds without a word until the small Bob leaves
# What the phone may change, and to what
CHOICES = {"volume": range(101), "whisper": (0, 1), "greeting": (0, 1), "wake": (0, 1), "popup": (0, 1), "bangla": (0, 1),
           "main_browser": ("windows", "brave", "edge"), "video": ("full", "window", "corner")}


def read():
    # {"door": ..., "phone": [(key, name)], "new": [(key, until when, name)]}
    found = {"door": "", "phone": [], "new": []}
    try:
        for line in FILE.read_text(encoding="utf-8").split("\n"):
            kind, _, rest = line.strip().partition(" ")
            if kind == "door":
                found["door"] = rest
            elif kind == "phone":
                key, _, name = rest.partition(" ")
                found["phone"].append((key, name))
            elif kind == "new":
                key, until, name = (rest.split(" ", 2) + ["", ""])[:3]
                found["new"].append((key, int(until) if until.isascii() and until.isdigit() and len(until) < 12 else 0, name))
    except OSError:
        pass
    return found


def phones():
    return read()["phone"]


def save(paired, new=()):
    FOLDER.mkdir(parents=True, exist_ok=True)
    lines = [f"door {read()['door'] or secrets.token_hex(16)}", *(f"phone {key} {name}" for key, name in paired),
             *(f"new {key} {until} {name}" for key, until, name in new)]
    temp = FILE.with_suffix(".tmp")
    temp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temp.replace(FILE)


def key_of(code):
    return hashlib.sha256(("bob phone 1 " + code.replace("-", "").upper()).encode()).hexdigest()


def add():
    # A code for one phone, for ten minutes. Smooth swaps it for a secret that only that phone and this PC know,
    # so whoever sees the code later can do nothing with it. A new code ends the one before.
    paired = phones()
    code = "".join(secrets.choice(LETTERS) for _ in range(16))
    number = next(n for n in range(1, 1000) if f"Phone {n}" not in [name for _, name in paired])
    save(paired, [(key_of(code), int(time.time()) + CODE_LASTS, f"Phone {number}")])
    return "-".join(code[i:i + 4] for i in range(0, 16, 4))


def ticket(code):
    # What the app scans or pastes: the code, and where this PC is
    return f"BOB:{code.replace('-', '')}/{address()}"


def picture(text):
    # The QR code, black on white with an empty edge
    import segno
    from PIL import Image
    rows = [bytes(0 if dark else 255 for dark in row) for row in segno.make(text, error="m", micro=False).matrix_iter(border=4)]
    image = Image.frombytes("L", (len(rows), len(rows)), b"".join(rows))
    return image.resize((image.width * 12, image.height * 12), Image.Resampling.NEAREST)


def no_code():
    # The code that was shown does not count any more
    save(phones())


def remove(key):
    now = read()
    save([phone for phone in now["phone"] if phone[0] != key], now["new"])


def address():
    # Of this PC at home. Nothing is sent: it only asks Windows which way it would go.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as way:
            way.connect(("192.168.255.255", 9))
            return way.getsockname()[0]
    except OSError:
        return ""


def catch_up():
    # Into the chat what Smooth did alone
    try:
        lines = [line for line in CHAT.read_text(encoding="utf-8").split("\n") if line]
        CHAT.unlink()
    except OSError:
        return
    for line in lines:
        said, _, answer = line.partition("\t")
        bob.remember(said, answer)


app = None                   # the big Bob's ui.App, or None in the small one
last = time.time()           # when the phone last wanted something


def state():
    now = "phone" if app is None else bob.current_state()
    return {"state": now, "whisper": bob.whisper, "chat": bob.history[-30:]}


def lists():
    with tasks.lock:
        return {**state(), "todo": list(tasks.todo), "reminders": [
            {"at": r["at"], "text": r["text"], "timer": bool(r.get("timer"))} for r in tasks.reminders]}


def choices():
    values = app.values if app else settings.load()
    return {**state(), "settings": {key: values[key] for key in CHOICES}}


def change(key, value):
    allowed = CHOICES.get(key)
    if allowed is None:
        return
    if not isinstance(allowed[0], str):
        value = int(value) if value.isascii() and value.isdigit() and len(value) < 4 else None
    if value not in allowed:
        return
    if isinstance(settings.DEFAULTS[key], bool):
        value = bool(value)
    if app is None:
        values = {**settings.load(), key: value}
        settings.save(values)
        bob.apply_quietly(values)
    elif key == "whisper":
        app.whisper(value)
    else:
        def keep():
            app.values[key] = value
            settings.save(app.values)
            app.apply()
            if app.panel and app.panel.window.winfo_exists():  # its pages show the old value
                app.panel.values[key] = value
                if key in app.panel.checks:
                    app.panel.checks[key].set(value)
        app.values[key] = value
        app.asked.append(keep)


def answer(question):
    # A word, and what belongs to it
    global last
    last = time.time()
    word, _, rest = question.partition(" ")
    rest = rest.strip()
    if word == "say" and rest:
        said = bob.from_phone(rest[:500])
        last = time.time()
        return {**state(), "answer": said, "ask": bool(bob.jobs.maybe)}
    if word == "clear":
        bob.forget_history()
    elif word == "set":
        change(*(rest.split(" ", 1) + [""])[:2])
        return choices()
    elif word == "settings":
        return choices()
    elif word == "add" and rest:
        with tasks.lock:
            tasks.todo.append(rest[:200])
            tasks.save()
        return lists()
    elif word == "done":
        with tasks.lock:
            if rest in tasks.todo:
                tasks.todo.remove(rest)
                tasks.save()
        return lists()
    elif word == "cancel":
        at, _, text = rest.partition(" ")
        when = float(at) if re.fullmatch(r"[0-9.]{1,20}(E[0-9]{1,2})?", at) and at.count(".") < 2 else 0
        with tasks.lock:
            tasks.reminders[:] = [r for r in tasks.reminders if not (abs(r["at"] - when) < 0.01 and r["text"] == text)]
            tasks.save()
        return lists()
    elif word == "lists":
        return lists()
    return state()


def proof(door, who, his, mine):
    return hmac.new(door.encode(), f"{who} {his} {mine}".encode(), hashlib.sha256).hexdigest()


def serve(caller, start):
    # One question from Smooth. start: the first bytes of it. Both first show that they know the word for this door,
    # without saying it: any program on this PC could knock here, or could have taken Bob's place.
    try:
        with caller:
            caller.settimeout(3)
            until = time.time() + 6

            def line(longest=9000):
                nonlocal start
                while b"\n" not in start:
                    more = caller.recv(4096)
                    if not more or len(start) > longest or time.time() > until:
                        raise OSError("hung up")
                    start += more
                first, start = start.split(b"\n", 1)
                return first.decode("utf-8", "replace").strip()
            his, mine, door = line(200).removeprefix("phone "), secrets.token_hex(16), read()["door"]
            if len(door) != 32 or len(his) != 32 or not his.isalnum():
                return
            caller.sendall(f"{mine} {proof(door, 'bob', his, mine)}\n".encode())
            if not hmac.compare_digest(line(200).encode(), proof(door, "smooth", his, mine).encode()):
                return
            question = line()
            bob.with_com()
            try:
                said = answer(question)
            except Exception as error:
                print("Phone:", repr(error))
                said = {**state(), "error": "That didn't work, sorry."}
            caller.settimeout(10)
            caller.sendall(json.dumps(said, ensure_ascii=False).encode("utf-8", "replace"))
    except (OSError, ValueError):
        pass


def small(door):
    # Bob without a window and without ears. He leaves after some quiet minutes, but never while a reminder is waiting.
    over = threading.Event()
    grow = []                # how to start the big Bob, if somebody at the PC wants him
    bob.jobs.on_quit = over.set
    bob.apply_quietly(settings.load())
    catch_up()

    def big(*more):
        grow.append(more)
        over.set()

    wishes = {b"here": lambda: None, b"bye": over.set, b"show": big, b"start": lambda: big("--quiet"), b"talk": lambda: big("--quiet")}

    def watched(caller):
        try:
            with caller:
                caller.sendall(b"bob\n")
                while not over.is_set():
                    caller.sendall(b"phone\n")
                    time.sleep(2)
        except OSError:
            pass

    def listen():
        while not over.is_set():
            try:
                caller, _ = door.accept()
                caller.settimeout(1)
                word = caller.recv(64)
            except OSError:
                continue
            if word.startswith(b"phone "):
                threading.Thread(target=serve, args=(caller, word), daemon=True).start()
            elif word.strip().startswith(b"watch"):
                threading.Thread(target=watched, args=(caller,), daemon=True).start()
            else:
                with caller:
                    wish = wishes.get(word.strip())
                    if wish:
                        try:
                            caller.sendall(b"bob")
                        except OSError:
                            pass
                        wish()

    threading.Thread(target=listen, daemon=True).start()
    while not over.wait(1):
        for text in tasks.due():
            bob.remember("Reminder", text)
            bob.speak(text, True)
        if time.time() - last > QUIET and not tasks.reminders and not bob.jobs.player_windows():
            break
    over.set()
    door.close()
    if grow:
        subprocess.Popen(autostart.command() + "".join(" " + word for word in grow[0]), close_fds=True)
