# The windows: start-up screen, BOB's button, the settings and the tray icon.
import os
import queue
import socket
import threading
import time
import tkinter as tk
from tkinter import messagebox

from pathlib import Path

from PIL import Image, ImageDraw, ImageTk

import autostart
import bob
import ear
import paths
import phone
import popup
import remove
import settings

# Blue and white only
BLUE, DARK, LIGHT, PALE = "#1e6ee6", "#0b2a66", "#6fb2ff", "#eaf2ff"
WHITE = "#ffffff"
# the ring round the button: (colour, thickness)
RINGS = {"loading": ("#b9d3fa", 10), "idle": (BLUE, 10), "listening": (WHITE, 26),
         "talking": (LIGHT, 18), "off": (DARK, 18)}
SIZE = 48                    # the button, in pixels
ALONE = 15                   # seconds without the Smooth bar until his round button comes out


def windows_only(window):
    # Lets the button be clicked without taking you out of your game
    if os.name != "nt":
        return
    import ctypes
    window.update_idletasks()
    user32 = ctypes.windll.user32
    handle = user32.GetParent(window.winfo_id()) or window.winfo_id()
    style = user32.GetWindowLongW(handle, -20)
    user32.SetWindowLongW(handle, -20, style | 0x08000000 | 0x00000080)


def full_screen_app():
    # True while a game or video covers the whole screen
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes

    class Monitor(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("whole", wintypes.RECT),
                    ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    front = user32.GetForegroundWindow()
    if not front:
        return False
    kind = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(wintypes.HWND(front), kind, 64)
    if kind.value in ("Progman", "WorkerW", "Shell_TrayWnd"):  # that is just the desktop
        return False
    box = wintypes.RECT()
    user32.GetWindowRect(wintypes.HWND(front), ctypes.byref(box))
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    monitor = Monitor()
    monitor.size = ctypes.sizeof(monitor)
    user32.GetMonitorInfoW(wintypes.HANDLE(user32.MonitorFromWindow(wintypes.HWND(front), 2)),
                           ctypes.byref(monitor))
    whole = monitor.whole
    return (box.left <= whole.left and box.top <= whole.top
            and box.right >= whole.right and box.bottom >= whole.bottom)


def no_frame(window):
    window.overrideredirect(True)
    window.attributes("-topmost", True)


def make_round(window):
    # Windows cuts the square window into a circle, so nothing shows behind it
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes
    window.update_idletasks()
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    user32.GetParent.restype = wintypes.HWND
    user32.GetParent.argtypes = [wintypes.HWND]
    gdi32.CreateEllipticRgn.restype = wintypes.HRGN
    user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
    handle = user32.GetParent(window.winfo_id()) or window.winfo_id()
    user32.SetWindowRgn(handle, gdi32.CreateEllipticRgn(0, 0, SIZE + 1, SIZE + 1), True)


class Splash:
    def __init__(self, root):
        self.window = tk.Toplevel(root)
        no_frame(self.window)
        self.window.configure(bg=PALE, highlightthickness=3, highlightbackground=BLUE,
                              highlightcolor=BLUE)
        x = (self.window.winfo_screenwidth() - 400) // 2
        y = (self.window.winfo_screenheight() - 480) // 2
        self.window.geometry(f"400x480+{x}+{y}")
        chef = Image.open(paths.ASSETS / "bob_full.png").convert("RGBA")
        chef.thumbnail((340, 360), Image.LANCZOS)
        self.picture = ImageTk.PhotoImage(chef)
        tk.Label(self.window, image=self.picture, bg=PALE, bd=0).pack(pady=(18, 8))
        self.text = tk.Label(self.window, text="Bob is waking up...", bg=PALE, fg=DARK,
                             font=("Segoe UI", 13, "bold"), wraplength=350)
        self.text.pack()
        self.track = tk.Canvas(self.window, width=260, height=6, bg="#c9dcfa", highlightthickness=0)
        self.track.pack(pady=16)
        self.runner = self.track.create_rectangle(0, 0, 70, 6, fill=BLUE, width=0)
        self.window.bind("<Button-1>", lambda event: self.window.withdraw())  # click to hide

    def update(self):
        at = time.time() * 200 % 330 - 70
        self.track.coords(self.runner, at, 0, at + 70, 6)
        if ear.progress:
            self.text.config(text=f"Getting Bob's ears, only once: {ear.progress}")
        else:
            self.text.config(text="Bob is waking up...")


class Button:
    def __init__(self, root, app):
        self.app = app
        self.window = tk.Toplevel(root)
        no_frame(self.window)
        width = self.window.winfo_screenwidth()
        x, y = app.values["button_x"], app.values["button_y"]
        if x is None or y is None or not -width < x < 2 * width:
            x, y = width - SIZE - 70, 2
        self.window.withdraw()
        self.window.geometry(f"{SIZE}x{SIZE}+{x}+{y}")
        self.label = tk.Label(self.window, bg=BLUE, bd=0, cursor="hand2")
        self.label.pack()
        face = Image.open(paths.ASSETS / "bob_icon.png").convert("RGBA")
        self.pictures = {}
        for state, (colour, ring) in RINGS.items():
            big = Image.new("RGBA", (192, 192), colour)
            inner = 192 - 2 * ring
            big.alpha_composite(face.resize((inner, inner), Image.LANCZOS), (ring, ring))
            self.pictures[state] = ImageTk.PhotoImage(big.resize((SIZE, SIZE), Image.LANCZOS))
        self.shown = None
        self.label.bind("<ButtonPress-1>", self.press)
        self.label.bind("<B1-Motion>", self.drag)
        self.label.bind("<ButtonRelease-1>", self.release)
        self.label.bind("<Button-3>", lambda event: app.open_settings())
        windows_only(self.window)
        make_round(self.window)

    def press(self, event):
        self.start = (event.x_root, event.y_root)
        self.offset = (event.x_root - self.window.winfo_x(), event.y_root - self.window.winfo_y())
        self.moved = False

    def drag(self, event):
        if abs(event.x_root - self.start[0]) + abs(event.y_root - self.start[1]) > 5:
            self.moved = True
        if self.moved:
            self.window.geometry(f"+{event.x_root - self.offset[0]}+{event.y_root - self.offset[1]}")

    def release(self, event):
        if not self.moved:
            bob.talk_button()
            return
        self.app.values.update(button_x=self.window.winfo_x(), button_y=self.window.winfo_y())
        settings.save(self.app.values)

    def update(self):
        state = bob.current_state()
        if state != self.shown:
            self.shown = state
            self.label.config(image=self.pictures[state])


def answer_calls(door, app):
    # The Smooth bar knocks here, and so does a second BOB.exe.
    # The door is open to programs on this PC only, and they can only ask what is listed here.
    wishes = {b"talk": bob.talk_button, b"show": app.open_settings, b"bye": app.quit,
              b"here": lambda: None, b"start": lambda: None}
    while True:
        try:
            caller, _ = door.accept()
        except OSError:
            return  # Bob is closing
        try:
            caller.settimeout(1)
            word = caller.recv(64)
            if word.startswith(b"phone "):
                threading.Thread(target=phone.serve, args=(caller, word), daemon=True).start()
                continue
            word = word.strip()
            if word in (b"watch", b"watch bar"):
                threading.Thread(target=tell_state, args=(caller, app, word == b"watch bar"),
                                 daemon=True).start()
                continue  # that thread hangs up
            with caller:
                wish = wishes.get(word)
                if wish:
                    app.asked.append(wish)
                    caller.sendall(b"bob")
        except OSError:
            caller.close()


def tell_state(caller, app, on_bar):
    # Tells the Smooth bar what Bob is doing, until it hangs up. While he is on the bar,
    # his round button is not needed.
    letters = queue.Queue(20)  # what the bar should show
    if on_bar:
        app.bars.append(letters)
    try:
        with caller:
            caller.sendall(b"bob\n")
            told, when = None, 0.0
            while True:
                while not letters.empty():
                    caller.sendall(f"say {letters.get()[:180]}\n".encode())
                state = bob.current_state()
                # Now and then again, to notice that the bar is gone
                if state != told or time.time() - when > 2:
                    caller.sendall(state.encode() + b"\n")
                    told, when = state, time.time()
                time.sleep(0.2)
    except OSError:
        pass
    finally:
        if on_bar:
            app.bars.remove(letters)


class App:
    def __init__(self, root, quiet=False):
        self.root = root
        self.bars = []           # Smooth's bars that show Bob: what each should write
        self.alone_since = time.time()
        self.values = settings.load()
        self.asked = []          # things the tray asked for; only this thread draws
        self.panel = None
        self.told_problem = False
        self.started = time.time()
        bob.apply(self.values)
        bob.skills.on_help = lambda: self.asked.append(lambda: (self.open_settings(), self.panel.show("Tasks")))
        bob.show = self.write
        bob.jobs.on_quit = lambda: self.asked.append(self.quit)
        bob.jobs.on_whisper = self.whisper
        phone.app = self
        phone.catch_up()
        self.popup = popup.Popup(root, self)
        self.quiet = quiet and bob.ears_ready() and self.values["set_up"]  # the first download is worth a window
        self.splash = None if self.quiet else Splash(root)  # its pictures are only loaded when they are shown
        self.button = Button(root, self)
        self.show_button()
        self.tray = self.make_tray()
        threading.Thread(target=bob.run_engine, daemon=True).start()
        self.ticks = 0
        self.tick()

    def make_tray(self):
        import pystray

        def ask(what):
            return lambda icon, item: self.asked.append(what)

        menu = pystray.Menu(
            pystray.MenuItem("Open Bob", ask(self.open_settings), default=True),
            pystray.MenuItem('Listen for "Hey Bob"', ask(self.toggle_wake),
                             checked=lambda item: self.values["wake"]),
            pystray.MenuItem("Whisper mode", ask(lambda: self.whisper(not self.values["whisper"])),
                             checked=lambda item: self.values["whisper"]),
            pystray.MenuItem("Quit Bob\tCtrl+Alt+B", ask(self.quit)))
        icon = pystray.Icon("BOB", Image.open(paths.ASSETS / "bob_icon.png"), "Bob", menu)
        icon.run_detached()
        return icon

    def apply(self):
        bob.apply(self.values)
        self.show_button()
        self.tray.update_menu()

    def write(self, text):
        # From any thread. If he is up, his bubble shows it by itself. Else it goes on the bar if there is one, or in a
        # notification. That makes a sound, so not in whisper mode.
        if self.popup.on or bob.must_show or bob.come_up and self.values["popup"]:
            return
        if self.bars:
            for letters in list(self.bars):
                try:
                    letters.put_nowait(text)
                except queue.Full:
                    pass
        elif not bob.whisper:
            self.asked.append(lambda: self.tray.notify(text[:200], "Bob"))

    def whisper(self, on):
        # From any thread
        bob.set_whisper(on)
        self.values["whisper"] = on

        def keep():
            settings.save(self.values)
            self.tray.update_menu()
            if self.panel and self.panel.window.winfo_exists() and "whisper" in self.panel.checks:
                self.panel.checks["whisper"].set(on)
        self.asked.append(keep)

    def button_wanted(self):
        # Only when he has been without a bar for a while. So it does not flash up while Smooth is still on its way.
        if self.bars:
            self.alone_since = time.time()
        return bool(self.values["button"] and not self.bars and time.time() - self.alone_since > ALONE)

    def show_button(self):
        self.button_on = self.button_wanted()
        if self.button_on:
            self.button.window.deiconify()
        else:
            self.button.window.withdraw()

    def toggle_wake(self):
        self.values["wake"] = not self.values["wake"]
        settings.save(self.values)
        self.apply()
        if self.panel and self.panel.window.winfo_exists():
            if "wake" in self.panel.checks:
                self.panel.checks["wake"].set(self.values["wake"])

    def open_settings(self):
        if self.panel and self.panel.window.winfo_exists():
            self.panel.window.deiconify()
        else:
            from settings_window import Settings  # not needed until now, so it does not slow the start
            self.panel = Settings(self.root, self)
        self.panel.window.lift()
        self.panel.window.focus_force()

    def tick(self):
        try:
            self.refresh()
        finally:
            self.root.after(100 if self.busy() else 250, self.tick)  # slower while nothing happens

    def busy(self):
        return bool(self.popup.on or self.splash or self.asked or bob.called or bob.thinking or bob.must_show or bob.come_up
                    or bob.current_state() not in ("idle", "off") or self.panel and self.panel.window.winfo_exists())

    def refresh(self):
        while self.asked:
            self.asked.pop(0)()
        self.ticks += 1
        self.button.update()
        self.popup.update()
        if self.panel and self.panel.window.winfo_exists():
            self.panel.update()
        if not self.splash and bob.state == "off" and not self.told_problem:
            self.splash = Splash(self.root)
        if self.splash:
            if bob.state == "loading":
                self.splash.update()
            elif bob.state == "off":
                if not self.told_problem:
                    self.told_problem = True
                    self.splash.window.deiconify()
                self.splash.text.config(text=f"Bob could not start: {bob.problem[:200]}\n"
                                             "Click to close this. Details are in bob.log.")
            elif self.quiet or time.time() - self.started > 0.8:  # long enough to be seen
                self.splash.window.destroy()
                self.splash = None
                if not self.values["set_up"]:  # the first start
                    self.open_settings()
        if self.button_on != self.button_wanted():
            self.show_button()
        if self.ticks % 10 == 0 and self.button_on:  # about once a second
            if full_screen_app():
                self.button.window.withdraw()
            else:
                self.button.window.deiconify()
                self.button.window.attributes("-topmost", True)  # stay above your bar

    def remove_bob(self):
        if remove.SETUP.is_file():
            return remove.start()  # it asks by itself
        sure = messagebox.askyesno(
            "Remove Bob",
            "Remove Bob from this PC?\n\nThis closes him and deletes BOB.exe, his desktop "
            "shortcut, the speech models, saved voices, chat, lists and settings.\n\nYour screenshots, "
            "Python and the code files stay.",
            icon="warning", default="no", parent=self.panel.window)
        if not sure:
            return
        try:
            remove.start()
        except OSError as error:
            messagebox.showerror("Remove Bob", f"Could not remove him: {error}",
                                 parent=self.panel.window)
            return
        self.quit()

    def quit(self):
        bob.stop_talking.set()
        bob.jobs.stop_music()
        bob.hearing.stop()
        self.tray.stop()
        self.root.destroy()


def leave_address():
    # Tells the Smooth bar how to start Bob
    try:
        folder = Path(os.environ["LOCALAPPDATA"]) / "BOB"
        folder.mkdir(exist_ok=True)
        (folder / "where.txt").write_text(autostart.command(), encoding="utf-8")
    except (KeyError, OSError) as error:
        print("Could not leave the address:", error)


def main(quiet=False, for_phone=False):
    only_one = socket.socket()
    if os.name == "nt":
        only_one.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)  # nobody else can take this door as well
    try:
        only_one.bind(("127.0.0.1", 47622))  # fails if BOB is already running
        only_one.listen(4)
    except OSError:
        if for_phone:
            return
        # Started twice by Smooth or Windows: nobody asked for a window. But if only his small form for the phone runs, it makes room.
        print("BOB is already running." if quiet else "BOB is already running, showing his window.")
        try:
            with socket.create_connection(("127.0.0.1", 47622), 1) as running:
                running.sendall(b"start" if quiet else b"show")
        except OSError:
            pass
        return
    leave_address()
    if for_phone:
        return phone.small(only_one)
    autostart.follow()
    if paths.FROZEN:
        try:
            bob.make_voice_folders()
        except OSError as error:
            print("Could not make the voice folders:", error)
    if os.name == "nt":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text, right positions
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BOB")
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    root.withdraw()
    root.report_callback_exception = lambda kind, error, trace: print("Window error:", repr(error))
    if os.name == "nt":
        root.iconbitmap(default=str(paths.ASSETS / "bob.ico"))
    app = App(root, quiet)
    threading.Thread(target=answer_calls, args=(only_one, app), daemon=True).start()
    root.mainloop()
    only_one.close()
