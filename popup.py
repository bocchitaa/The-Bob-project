# Bob comes up with his sign when you say only his name or "Bob, come up", says things in a speech bubble, and goes down again when he is done.
# The window is made with Windows itself: tkinter's windows have no see-through edges, and take the focus from your game.
import ctypes
import math
import time
from ctypes import wintypes

import numpy as np
from PIL import Image, ImageDraw

import bob
import paths

WIDTH, HEIGHT = 370, 185                  # the window, at 100 % size
TALL = 150                               # Bob, from his shoes to his hat
LEFT = 16                                # where he stands in it
TEXT = 205                               # the longest line in his bubble
FLOOR = 50                               # he stands on the bar, this far above the edge of the screen
UP, DOWN = 0.4, 0.22                     # seconds to come and go
BODY = (123, 56, 795, 1100)              # Bob in his picture, and in there his sign and his mouth
SIGN, MOUTH, NOSE = (4, 658, 343, 874), 540, 382
BLUE, SKY = (31, 102, 238), (98, 160, 255)
# (bubble, big words, small words)
LIGHT_LOOK = ((255, 255, 255), (16, 33, 63), (91, 109, 140))
DARK_LOOK = ((19, 31, 54), (234, 241, 255), (147, 168, 204))

user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for function, answer, takes in (
        (user32.CreateWindowExW, wintypes.HWND, [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, *[ctypes.c_int] * 4,
                                                 wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p]),
        (user32.DefWindowProcW, ctypes.c_ssize_t, [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]),
        (user32.LoadCursorW, wintypes.HANDLE, [wintypes.HINSTANCE, ctypes.c_void_p]),
        (user32.ShowWindow, wintypes.BOOL, [wintypes.HWND, ctypes.c_int]),
        (user32.SetWindowPos, wintypes.BOOL, [wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT]),
        (user32.DrawTextW, ctypes.c_int, [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.RECT), wintypes.UINT]),
        (user32.UpdateLayeredWindow, wintypes.BOOL, [wintypes.HWND, wintypes.HDC, ctypes.c_void_p, ctypes.c_void_p, wintypes.HDC,
                                                     ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]),
        (gdi32.CreateCompatibleDC, wintypes.HDC, [wintypes.HDC]),
        (gdi32.CreateDIBSection, wintypes.HBITMAP, [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p),
                                                    wintypes.HANDLE, wintypes.DWORD]),
        (gdi32.CreateFontW, wintypes.HFONT, [*[ctypes.c_int] * 5, *[wintypes.DWORD] * 8, wintypes.LPCWSTR]),
        (gdi32.SelectObject, wintypes.HGDIOBJ, [wintypes.HDC, wintypes.HGDIOBJ]),
        (gdi32.SetTextColor, wintypes.DWORD, [wintypes.HDC, wintypes.DWORD]),
        (gdi32.SetBkMode, ctypes.c_int, [wintypes.HDC, ctypes.c_int]),
        (gdi32.DeleteObject, wintypes.BOOL, [wintypes.HGDIOBJ]),
        (gdi32.DeleteDC, wintypes.BOOL, [wintypes.HDC])):
    function.restype, function.argtypes = answer, takes


ANSWER = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t)


class Kind(ctypes.Structure):  # WNDCLASSW
    _fields_ = [("style", wintypes.UINT), ("answer", ANSWER), ("extra", ctypes.c_int), ("more", ctypes.c_int),
                ("program", wintypes.HINSTANCE), ("icon", wintypes.HANDLE), ("cursor", wintypes.HANDLE), ("back", wintypes.HANDLE),
                ("menu", wintypes.LPCWSTR), ("name", wintypes.LPCWSTR)]


class Canvas:
    # A piece of memory that Windows can draw into and show
    def __init__(self, width, height):
        self.width, self.height = width, height
        head = np.zeros(10, dtype=np.int32)  # BITMAPINFOHEADER, 32 bits a point, the first line on top
        head[:3] = 40, width, -height
        head[3] = 1 | 32 << 16
        self.dc = gdi32.CreateCompatibleDC(None)
        bits = ctypes.c_void_p()
        self.map = gdi32.CreateDIBSection(None, head.ctypes.data, 0, ctypes.byref(bits), None, 0)
        self.before = gdi32.SelectObject(self.dc, self.map)
        memory = (ctypes.c_uint8 * (width * height * 4)).from_address(bits.value)
        self.points = np.frombuffer(memory, dtype=np.uint8).reshape(height, width, 4)

    def close(self):
        gdi32.SelectObject(self.dc, self.before)
        gdi32.DeleteObject(self.map)
        gdi32.DeleteDC(self.dc)


def words(text, width, size, bold=False, lines=4):
    # The text as a mask. Windows writes it, because it knows how to join Bangla letters.
    # Three times as big and then shrunk, which keeps small letters even.
    width, size = width * 3, size * 3
    height = round(size * 1.4) * lines
    canvas = Canvas(width, height)
    font = gdi32.CreateFontW(-size, 0, 0, 0, 600 if bold else 400, 0, 0, 0, 1, 0, 0, 4, 0, "Segoe UI Semibold" if bold else "Segoe UI")
    old = gdi32.SelectObject(canvas.dc, font)
    gdi32.SetTextColor(canvas.dc, 0xFFFFFF)
    gdi32.SetBkMode(canvas.dc, 1)
    box = wintypes.RECT(0, 0, width, height)
    # wrap, no & marks, whole lines only, "..." if there is more
    user32.DrawTextW(canvas.dc, text, -1, ctypes.byref(box), 0x10 | 0x800 | 0x2000 | 0x8000)
    gdi32.GdiFlush()
    mask = Image.fromarray(canvas.points[:, :, 1].copy(), "L")
    gdi32.SelectObject(canvas.dc, old)
    gdi32.DeleteObject(font)
    canvas.close()
    box = mask.getbbox()
    if not box:
        return None
    mask = mask.crop((0, 0, *box[2:]))
    return mask.resize((mask.width // 3 + 1, mask.height // 3 + 1), Image.BOX)


def dark():
    try:
        import darkdetect
        return bool(darkdetect.isDark())
    except Exception:
        return False


class Popup:
    def __init__(self, root, app):
        self.app = app
        self.window = None               # only made when he is called for the first time
        self.root = root
        self.on = False                  # should he be up?
        self.high = 0.0                  # 0 = away, 1 = up
        self.sent_away = 0.0             # when you clicked him away
        self.written = {}                # words already drawn

    def make(self):
        self.scale = k = self.root.winfo_fpixels("1i") / 96
        self.size = round(WIDTH * k), round(HEIGHT * k)
        self.kind = Kind(answer=ANSWER(self.on_message), name="BobComesUp", cursor=user32.LoadCursorW(None, 32649))  # a hand
        user32.RegisterClassW(ctypes.byref(self.kind))
        # see-through, on top, not on the taskbar, never in front of what you are typing in
        self.window = user32.CreateWindowExW(0x80000 | 0x8 | 0x80 | 0x08000000, "BobComesUp", "Bob", 0x80000000,
                                             0, 0, *self.size, None, None, None, None)
        chef = Image.open(paths.ASSETS / "bob_full.png").convert("RGBA").crop(BODY)
        self.small = TALL * k / chef.height  # how much smaller than his picture
        self.chef = chef.resize((round(chef.width * self.small), round(TALL * k)), Image.LANCZOS)
        self.canvas = Canvas(*self.size)

    def on_message(self, window, message, w, l):
        if message == 0x201:  # a click
            self.away()
            return 0
        if message == 0x21:  # and that click does not bring him to the front
            return 3
        return user32.DefWindowProcW(window, message, w, l)

    def away(self):
        # A click: he stops talking and goes
        self.sent_away = time.time()
        bob.stop_talking.set()
        bob.stop_listening()

    def wanted(self):
        # He comes up when you call only him, or for an answer you have to read. Then he stays until all is said.
        busy = bob.thinking or bob.current_state() in ("listening", "talking") or time.time() < bob.show_until
        called = self.on or bob.must_show or bob.come_up and self.app.values["popup"]
        return bool(busy and called and bob.turn >= self.sent_away)

    def update(self):
        # Ten times a second. The quick drawing only runs while he can be seen.
        wanted = self.wanted()
        if wanted and not self.on and self.high == 0:
            if not self.window:
                self.make()
            self.written.clear()
            self.look = {"light": LIGHT_LOOK, "dark": DARK_LOOK}.get(self.app.values["look"]) or (DARK_LOOK if dark() else LIGHT_LOOK)
            self.bubble = None
            self.last = time.perf_counter()
            self.on = True
            self.draw()
            self.root.after(15, self.step)
        self.on = wanted

    def step(self):
        now = time.perf_counter()
        passed, self.last = min(0.1, now - self.last), now
        self.high = min(1.0, self.high + passed / UP) if self.on else max(0.0, self.high - passed / DOWN)
        if self.high == 0 and not self.on:
            user32.ShowWindow(self.window, 0)
            return
        self.draw(passed)
        self.root.after(20, self.step)

    def mask(self, text, size, bold=False, lines=4):
        key = text, size, bold, lines
        if key not in self.written:
            if len(self.written) > 20:
                self.written.clear()
            self.written[key] = words(text, round(TEXT * self.scale), round(size * self.scale), bold, lines)
        return self.written[key]

    def content(self):
        # What the bubble says: [(mask, colour, room below)], and whether the three dots are moving
        _, big, small = self.look
        rows = [(self.mask("Whisper mode", 10), BLUE if big[0] < 128 else SKY, 4)] if bob.whisper else []
        if bob.current_state() == "listening":
            return [*rows, (self.mask("I\u2019m listening, sir.", 13, True), big, 0)], False
        if bob.said:
            rows.append((self.mask(f"\u201c{bob.said}\u201d", 11, lines=2), small, 3))
        if bob.answer:
            rows.append((self.mask(bob.answer, 13, True, 5), big, 0))
        return rows, bob.thinking and not bob.answer

    def draw(self, passed=0.0):
        k, (width, height) = self.scale, self.size
        now = time.perf_counter()
        state = bob.current_state()
        picture = Image.new("RGBA", self.size)

        # He jumps up a little too high and lands on the bar. While he talks he bobs.
        t = self.high - 1
        rise = 1 + 2.2 * t ** 3 + 1.2 * t ** 2 if self.on else self.high
        hop = 6 * abs(math.sin(now * 8)) if state == "talking" else 0
        head = round(height - (TALL * rise + hop) * k)
        left = round(LEFT * k)
        if state == "listening":
            self.light(picture, left, head, now)
        picture.alpha_composite(self.chef, (left, max(0, head)))

        rows, dots = self.content()
        rows = [row for row in rows if row[0]]
        if self.high > 0.6 and (rows or dots):
            wide = max([mask.width for mask, _, _ in rows] + [round(36 * k)]) + 28 * k
            tall = sum(mask.height + room * k for mask, _, room in rows) + (12 * k if dots else 0) + 22 * k
            was = self.bubble or (wide * 0.7, tall * 0.7)
            soft = min(1, passed * 16)
            self.bubble = was[0] + (wide - was[0]) * soft, was[1] + (tall - was[1]) * soft
            self.speech(picture, rows, dots, left + self.chef.width + round(2 * k), round(height - (TALL - MOUTH * self.small / k) * k), now)
        self.put(picture, min(1.0, self.high * 3))

    def light(self, picture, left, head, now):
        # His sign shines, more when you speak up
        k = self.scale
        glow = 3 + 2 * math.sin(now * 4) + 10 * min(1, bob.level * 1.6)
        layer = Image.new("RGBA", self.size)
        pen = ImageDraw.Draw(layer)
        box = [n * self.small for n in SIGN]
        for step in range(14, 0, -1):
            out = glow * k * step / 14
            pen.rounded_rectangle((left + box[0] - out, head + box[1] - out, left + box[2] + out, head + box[3] + out),
                                  6 * k + out, fill=(*SKY, 14 + (14 - step) * 12))
        picture.alpha_composite(layer)

    def speech(self, picture, rows, dots, x, mouth, now):
        # The bubble, with its tip at his mouth. Drawn three times as big and shrunk, so the edges are smooth.
        k = self.scale
        colour = self.look[0]
        wide, tall = (round(n) for n in self.bubble)
        tip, line = round(9 * k), 1.5 * k
        top = max(round(4 * k), min(mouth - tall // 2, self.size[1] - tall - round(8 * k)))
        big = Image.new("RGBA", ((wide + tip) * 3, tall * 3))
        pen = ImageDraw.Draw(big)
        at = (mouth - top) * 3
        for inner, paint in ((0, BLUE), (line * 3, colour)):  # a blue edge, then the inside
            pen.rounded_rectangle((tip * 3 + inner, inner, big.width - 1 - inner, big.height - 1 - inner), 13 * k * 3 - inner, fill=(*paint, 255))
            pen.polygon([(inner * 2.4, at), (tip * 3 + inner + 3, at - 18 * k + inner * 1.2), (tip * 3 + inner + 3, at + 18 * k - inner * 1.2)], fill=(*paint, 255))
        picture.alpha_composite(big.resize((wide + tip, tall), Image.LANCZOS), (x, top))

        inside = Image.new("RGBA", (max(1, wide - round(8 * k)), max(1, tall - round(8 * k))), (*colour, 255))  # cuts words off while the bubble still grows
        y = round(7 * k)
        for mask, paint, room in rows:
            inside.paste(Image.new("RGBA", mask.size, (*paint, 255)), (round(10 * k), y), mask)
            y += mask.height + round(room * k)
        if dots:
            for n in range(3):
                lift = 3 * max(0, math.sin(now * 6 - n * 0.9))
                dot = Image.new("L", (round(18 * k), round(18 * k)))
                ImageDraw.Draw(dot).ellipse((0, 0, dot.width - 1, dot.height - 1), fill=255)
                dot = dot.resize((round(6 * k), round(6 * k)), Image.LANCZOS)
                inside.paste(Image.new("RGBA", dot.size, (*BLUE, 255)), (round((13 + n * 11) * k), y + round((4 - lift) * k)), dot)
        shape = Image.new("L", inside.size)
        ImageDraw.Draw(shape).rounded_rectangle((0, 0, inside.width - 1, inside.height - 1), 9 * k, fill=255)
        picture.paste(inside, (x + tip + round(4 * k), top + round(4 * k)), shape)

    def put(self, picture, strength):
        points = np.asarray(picture).astype(np.uint16)
        alpha = points[:, :, 3:]
        self.canvas.points[:, :, :3] = (points[:, :, 2::-1] * alpha + 127) // 255  # Windows wants blue first, already mixed
        self.canvas.points[:, :, 3] = alpha[:, :, 0]
        x = self.root.winfo_screenwidth() // 2 - round(LEFT * self.scale + NOSE * self.small)  # his nose in the middle of the screen
        y = self.root.winfo_screenheight() - self.size[1] - round(FLOOR * self.scale)
        blend = (ctypes.c_uint8 * 4)(0, 0, round(255 * strength), 1)
        user32.UpdateLayeredWindow(self.window, None, ctypes.byref(wintypes.POINT(x, y)), ctypes.byref(wintypes.SIZE(*self.size)),
                                   self.canvas.dc, ctypes.byref(wintypes.POINT(0, 0)), 0, ctypes.byref(blend), 2)
        user32.SetWindowPos(self.window, -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x40)  # shown above the others, without taking the focus
