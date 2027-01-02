# Bob's window: talk and chat, everything he can do, lists, and his settings.
import math
import os
import re
import threading
import time
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageTk

import autostart
import bob
import ear
import paths
import phone
import prayer
import settings
import skills
import tasks

# (light, dark). Blue and white, like his scarf, his sign and his apron
BLUE, HOVER, LIGHT = ("#1f66ee", "#3d86ff"), ("#1753cc", "#62a0ff"), ("#a9c8fb", "#3a5689")
ON = "#ffffff"                                   # words on the blue
SIDE = ("#ffffff", "#0d182b")
CHOSEN = ("#e2ecff", "#1c3157")                  # the page you are on, and what the mouse is over
PAGE, CARD, LINE = ("#edf3fd", "#0a1220"), ("#ffffff", "#131f36"), ("#e3ebf8", "#223456")
FIELD, TEXT, SOFT = ("#edf3fd", "#1c2c4c"), ("#10213f", "#eaf1ff"), ("#5b6d8c", "#93a8cc")
OFF = ("#bccbe3", "#3a4f7d")
WHITE = "#ffffff"
SKY, SEA = ((104, 170, 255), (31, 102, 238)), ((38, 92, 190), (18, 48, 112))  # behind Bob, from top to bottom: light, dark
FONT = "Segoe UI"
WORDS = {"loading": "Waking up", "idle": "Ready", "listening": "Listening", "talking": "Talking", "off": "Stopped"}
# The ring round the talk button
DOTS = {"loading": "#a9b9d3", "idle": "#a9c8fb", "listening": "#1f66ee", "talking": "#62a0ff", "off": "#e5484d"}
# What he says above his head, and the words under the button
TALK = {"loading": "Waking up", "idle": "Ready", "listening": "Listening", "talking": "Talking", "off": "Stopped"}
CLICK = {"loading": "", "idle": "Click to talk", "listening": "Click to stop", "talking": "Click to stop him", "off": ""}
PAGES = ("Talk", "Tasks", "Lists", "Hearing", "Voice", "Phone", "System")
ROUND = 20                                       # the corners of the big parts
CHAT_SHOWN = 30                                  # the chat shows this many of the last commands
LOOKS = {"auto": "Like Windows", "light": "Light", "dark": "Dark"}
RESTS = {"Right away (least memory)": 5, "After 30 seconds": 30, "After 5 minutes": 300, "After an hour (fastest)": 3600}
BROWSERS = {"windows": "The one Windows uses", "brave": "Brave", "edge": "Microsoft Edge"}
NO_CITY = "Choose a city"
VIDEOS = {"full": "Big (maximised)", "window": "In a smaller window", "corner": "Small, in a corner"}
SAVED = ("Hearing", "Voice", "System")   # the pages with a Save button


def font(size=14, weight="normal"):
    # The half-bold Segoe looks calmer than the bold one
    return ctk.CTkFont("Segoe UI Semibold" if weight == "bold" else FONT, size)


def now(colour):
    # The right one of the two, for the parts that are not from customtkinter
    return colour[ctk.get_appearance_mode() == "Dark"] if isinstance(colour, tuple) else colour


# The icons are letters of a font that comes with Windows: 11 has the first file, 10 the second
ICONS = {"Talk": "\ue8bd", "Tasks": "\ue9d5", "Lists": "\uea8f", "Hearing": "\ue720", "Voice": "\ue767", "Phone": "\ue8ea", "System": "\ue713",
         "Send": "\ue724", "Quit": "\ue7e8", "Clear": "\ue74d", "Search": "\ue721"}


def drawing(name, colour, size=72):
    for file in ("SegoeIcons.ttf", "segmdl2.ttf"):
        try:
            letters = ImageFont.truetype(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Fonts", file), size)
            break
        except OSError:
            letters = None
    picture = Image.new("RGBA", (size, size))
    if letters:
        ImageDraw.Draw(picture).text((size / 2, size / 2), ICONS[name], font=letters, fill=colour, anchor="mm")
    return picture


def icon(name, colour, size=18):
    light, dark = colour if isinstance(colour, tuple) else (colour, colour)
    return ctk.CTkImage(drawing(name, light), drawing(name, dark), size=(size, size))


def disc(size, colour, thick=0):
    # A round spot, or a ring if it has a thickness. Drawn four times as big and shrunk, so its edge is smooth.
    big = Image.new("L", (size * 4, size * 4))
    ImageDraw.Draw(big).ellipse((2, 2, size * 4 - 3, size * 4 - 3), **({"outline": 255, "width": round(thick * 4)} if thick else {"fill": 255}))
    picture = Image.new("RGBA", (size, size), colour)
    picture.putalpha(big.resize((size, size), Image.LANCZOS))
    return picture


def switch_picture(on, dark):
    # A switch, drawn four times as big: CTkImage shrinks it
    picture = Image.new("RGBA", (176, 96))
    pen = ImageDraw.Draw(picture)
    pen.rounded_rectangle((0, 0, 175, 95), 48, fill=(BLUE if on else OFF)[dark])
    left = 92 if on else 12
    pen.ellipse((left, 12, left + 72, 84), fill=WHITE)
    return picture


def kitchen(width, height, counter, scale):
    # Two pictures: the blue wall behind Bob, and the white counter in front of him
    top, bottom = now((SKY, SEA))
    wall = Image.new("RGB", (1, height))
    for y in range(height):
        wall.putpixel((0, y), tuple(round(a + (b - a) * y / height) for a, b in zip(top, bottom)))
    wall = wall.resize((width, height)).convert("RGBA")
    glow = round(290 * scale)
    light = Image.new("RGBA", wall.size)
    light.paste(disc(glow, (255, 255, 255)), ((width - glow) // 2, counter - round(250 * scale)))
    wall = Image.blend(wall, Image.alpha_composite(wall, light), 0.16)
    front = Image.new("RGBA", (width, height))
    pen = ImageDraw.Draw(front)
    pen.rectangle((0, counter, width, height), fill=now(CARD))
    pen.rectangle((0, counter, width, counter + round(9 * scale)), fill=now(("#cfe0fb", "#2a4170")))
    # Both with round corners
    corners = Image.new("L", (width * 3, height * 3))
    ImageDraw.Draw(corners).rounded_rectangle((0, 0, width * 3 - 1, height * 3 - 1), round(ROUND * 3 * scale), fill=255)
    corners = corners.resize((width, height), Image.LANCZOS)
    ground = Image.new("RGBA", (width, height), now(PAGE))
    ground.paste(wall, mask=corners)
    front.putalpha(ImageChops.multiply(front.getchannel("A"), corners))
    return ground, front


def paint_title_bar(window):
    # Windows 11 gives the title bar the colour of the page; Windows 10 leaves it as it is
    if not paths.WINDOWS:
        return
    import ctypes
    handle = ctypes.windll.user32.GetParent(window.winfo_id())
    for what, colour in ((35, now(SIDE)), (36, now(TEXT))):
        red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
        value = ctypes.c_int(blue << 16 | green << 8 | red)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, what, ctypes.byref(value), 4)


class Settings:
    def __init__(self, root, app):
        self.app, self.values = app, dict(app.values)
        ctk.set_appearance_mode({"light": "light", "dark": "dark"}.get(self.values["look"], "system"))
        self.window = window = ctk.CTkToplevel(root, fg_color=PAGE)
        window.title("Bob")
        window.geometry("1040x700")
        window.minsize(900, 600)
        if paths.WINDOWS:  # CTk puts its own icon there a moment later
            window.after(300, lambda: window.winfo_exists() and window.iconbitmap(str(paths.ASSETS / "bob.ico")))
        window.grid_columnconfigure(1, weight=1)
        window.grid_rowconfigure(0, weight=1)
        window.after(350, lambda: window.winfo_exists() and paint_title_bar(window))
        self.boxes = {}  # the white box that a page is filling with rows
        self.face = Image.open(paths.ASSETS / "bob_icon.png").convert("RGBA").resize((288, 288), Image.LANCZOS)
        self.checks, self.tabs, self.pages = {}, {}, {}
        self.builders = {"Talk": self.talk_page, "Tasks": self.all_tasks, "Lists": self.lists, "Hearing": self.hearing,
                         "Voice": self.voice_page, "Phone": self.phone_page, "System": self.system, "Setup": self.setup_page}
        self.sidebar(window).grid(row=0, column=0, rowspan=2, sticky="ns")

        self.foot = ctk.CTkFrame(window, fg_color=CARD, corner_radius=0, height=60)
        self.message = ctk.CTkLabel(self.foot, text="", font=font(13), text_color=BLUE)
        self.message.pack(side="left", padx=24, pady=13)
        self.push(self.foot, "Save", self.save, width=110).pack(side="right", padx=(8, 24), pady=13)
        self.shown_lists = self.shown_history = self.on = self.meter = None
        self.show("Talk" if self.values["set_up"] else "Setup")

    def sidebar(self, window):
        side = ctk.CTkFrame(window, fg_color=SIDE, corner_radius=0, width=196)
        side.pack_propagate(False)
        top = ctk.CTkFrame(side, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(18, 18))
        ctk.CTkLabel(top, text="", image=ctk.CTkImage(self.face, size=(40, 40))).pack(side="left")
        words = ctk.CTkFrame(top, fg_color="transparent")
        words.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(words, text="Bob", font=font(17, "bold"), text_color=TEXT, height=20).pack(anchor="w")
        self.status = ctk.CTkLabel(words, text="", font=font(12), text_color=SOFT, height=16)
        self.status.pack(anchor="w")
        self.icons = {name: (icon(name, SOFT), icon(name, BLUE)) for name in PAGES}  # (not chosen, chosen)
        for name in PAGES:
            tab = ctk.CTkButton(side, text="  " + name, image=self.icons[name][0], anchor="w", height=42, corner_radius=10,
                                font=font(14), fg_color="transparent", hover_color=CHOSEN, text_color=TEXT,
                                text_color_disabled=LIGHT, state="normal" if self.values["set_up"] else "disabled",
                                command=lambda n=name: self.show(n))
            tab.pack(fill="x", padx=12, pady=1)
            self.tabs[name] = tab
        ctk.CTkButton(side, text="  Quit Bob", image=icon("Quit", SOFT), anchor="w", height=42, corner_radius=10, font=font(14),
                      fg_color="transparent", hover_color=CHOSEN, text_color=SOFT, command=self.app.quit).pack(side="bottom", fill="x", padx=12, pady=12)
        return side

    # ---- parts ----

    def push(self, parent, text, action, quiet=False, width=90, height=34):
        look = dict(fg_color=FIELD, hover_color=LINE, text_color=TEXT) if quiet else dict(
            fg_color=BLUE, hover_color=HOVER, text_color=ON)
        return ctk.CTkButton(parent, text=text, command=action, width=width, height=height,
                             corner_radius=height // 2, font=font(13, "bold"), **look)

    def section(self, page, title=""):
        # A new white box. The cards after this go into it, with a thin line between them.
        if title:
            ctk.CTkLabel(page, text=title, font=font(14, "bold"), text_color=TEXT, height=20).pack(anchor="w", padx=32, pady=(14, 6))
        self.boxes[page] = box = ctk.CTkFrame(page, fg_color=CARD, corner_radius=16)
        box.pack(fill="x", padx=(28, 20), pady=(0, 10))
        return box

    def card(self, page, title, hint="", below=False):
        # Words on the left, room for a control on the right or below
        box = self.boxes.get(page) or self.section(page)
        first = not box.winfo_children()
        if not first:
            ctk.CTkFrame(box, fg_color=LINE, height=2, corner_radius=0).pack(fill="x", padx=20)
        card = ctk.CTkFrame(box, fg_color="transparent")
        card.pack(fill="x", padx=20, pady=3)
        card.grid_columnconfigure(0, weight=1)
        words = ctk.CTkFrame(card, fg_color="transparent")
        words.grid(row=0, column=0, sticky="w", pady=11)
        ctk.CTkLabel(words, text=title, font=font(14), text_color=TEXT, height=20).pack(anchor="w")
        if hint:
            ctk.CTkLabel(words, text=hint, font=font(12), text_color=SOFT, height=18,
                         justify="left", wraplength=400).pack(anchor="w")
        room = ctk.CTkFrame(card, fg_color="transparent")
        room.grid(row=1 if below else 0, column=0 if below else 1,
                  sticky="ew" if below else "e", pady=(0, 14) if below else 10)
        return room

    def toggle(self, room, variable):
        if not hasattr(self, "switches"):  # (off, on)
            self.switches = [ctk.CTkImage(switch_picture(on, 0), switch_picture(on, 1), size=(44, 24)) for on in (False, True)]

        def click():
            variable.set(not variable.get())
        button = ctk.CTkButton(room, text="", width=44, height=24, fg_color="transparent", hover=False, command=click)
        button.pack()
        show = lambda *_: button.winfo_exists() and button.configure(image=self.switches[bool(variable.get())])
        variable.trace_add("write", show)
        show()

    def switch(self, page, key, title, hint=""):
        self.checks[key] = ctk.BooleanVar(value=self.values.get(key, False))
        self.toggle(self.card(page, title, hint), self.checks[key])

    def entry(self, parent, variable, width=250, **more):
        return ctk.CTkEntry(parent, textvariable=variable, width=width, height=36, corner_radius=10, border_width=1,
                            border_color=LINE, fg_color=FIELD, text_color=TEXT, font=font(13), **more)

    def menu(self, room, variable, values, width=250):
        ctk.CTkOptionMenu(room, variable=variable, values=values, width=width, height=34, corner_radius=10,
                          fg_color=FIELD, button_color=FIELD, button_hover_color=LINE, text_color=TEXT,
                          dropdown_fg_color=CARD, dropdown_text_color=TEXT, dropdown_hover_color=FIELD,
                          font=font(13), dropdown_font=font(13), dynamic_resizing=False).pack()

    def slider(self, room, variable, low, high, unit):
        label = ctk.CTkLabel(room, text=f"{variable.get()}{unit}", width=52, font=font(13, "bold"), text_color=BLUE)

        def moved(value):
            variable.set(round(value))
            label.configure(text=f"{variable.get()}{unit}")
        bar = ctk.CTkSlider(room, from_=low, to=high, width=230, command=moved, progress_color=BLUE,
                            button_color=BLUE, button_hover_color=HOVER, fg_color=LINE)
        bar.set(variable.get())
        bar.pack(side="left")
        label.pack(side="left", padx=(8, 0))

    def heading(self, page, title, hint=""):
        ctk.CTkLabel(page, text=title, font=font(26, "bold"), text_color=TEXT, height=34).pack(anchor="w", padx=30, pady=(24, 0 if hint else 14))
        if hint:
            ctk.CTkLabel(page, text=hint, font=font(14), text_color=SOFT, height=22).pack(anchor="w", padx=30, pady=(2, 14))

    # ---- first start ----

    def setup_page(self, page):
        self.heading(page, "Set up Bob", "One thing and he is ready. You can change it later under Hearing.")
        self.microphone_card(page)
        self.section(page)
        self.startup = ctk.BooleanVar(value=bool(autostart.current()))
        self.toggle(self.card(page, "Open when Windows starts", "Also ends the wait Windows gives your startup apps."), self.startup)
        room = ctk.CTkFrame(page, fg_color="transparent")
        room.pack(fill="x", padx=30, pady=(8, 24))
        self.push(room, "Start using Bob", self.finish_setup, width=170, height=42).pack(side="left")
        self.setup_message = ctk.CTkLabel(room, text="", font=font(13), text_color=BLUE)
        self.setup_message.pack(side="left", padx=16)

    def finish_setup(self):
        new = dict(microphone=self.chosen_microphone(), set_up=True)
        self.app.values.update(new)
        try:
            settings.save(self.app.values)
            if self.startup.get() or autostart.current():
                autostart.set_on(self.startup.get())
        except (ImportError, OSError) as error:
            self.setup_message.configure(text=f"Could not save: {error}")
            return
        self.values.update(self.app.values)
        self.app.apply()
        self.meter = None
        self.pages.pop("Setup").destroy()
        for tab in self.tabs.values():
            tab.configure(state="normal")
        self.show("Talk")

    # ---- talk ----

    def talk_page(self, page):
        # Bob on the left, behind his counter with the talk button on it. The chat on the right.
        self.scale = scale = ctk.ScalingTracker.get_widget_scaling(self.window)
        page.grid_columnconfigure(1, weight=1)
        page.grid_rowconfigure(0, weight=1)
        self.stage = tk.Canvas(page, width=round(318 * scale), highlightthickness=0, bd=0, bg=now(PAGE), cursor="hand2", takefocus=1)
        self.stage.grid(row=0, column=0, sticky="ns", padx=(round(18 * scale), 0), pady=round(18 * scale))
        for press in ("<Button-1>", "<Return>", "<space>"):
            self.stage.bind(press, lambda event: bob.talk_button())
        self.stage_look, self.phase = None, 0.0

        chat = ctk.CTkFrame(page, fg_color=CARD, corner_radius=ROUND)
        chat.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        top = ctk.CTkFrame(chat, fg_color="transparent")
        top.pack(fill="x", padx=(22, 14), pady=(16, 4))
        ctk.CTkLabel(top, text="Chat", font=font(18, "bold"), text_color=TEXT).pack(side="left")
        ctk.CTkButton(top, text="Clear", image=icon("Clear", SOFT, 14), width=20, height=32, corner_radius=10, font=font(13), fg_color="transparent",
                      hover_color=CHOSEN, text_color=SOFT, command=bob.forget_history).pack(side="right")
        self.command_bar(chat).pack(side="bottom", fill="x", padx=16, pady=(8, 16))
        chips = ctk.CTkFrame(chat, fg_color="transparent")
        chips.pack(side="bottom", fill="x", padx=16)
        for text, command in (("YouTube", "open youtube"), ("Play lofi", "play lofi"), ("Screenshot", "take a screenshot"),
                              ("Prayer times", "prayer times") if prayer.city(self.values["city"]) else ("Weather", "how's the weather")):
            self.chip(chips, text, command).pack(side="left", padx=(0, 6))
        self.past = ctk.CTkScrollableFrame(chat, fg_color="transparent", corner_radius=0,
                                           scrollbar_button_color=LINE, scrollbar_button_hover_color=LIGHT)
        self.past.pack(fill="both", expand=True, padx=(12, 6), pady=(0, 6))
        self.shown_history = None
        self.small_face = ctk.CTkImage(self.face, size=(30, 30))

    def chip(self, parent, text, command):
        return ctk.CTkButton(parent, text=text, width=20, height=32, corner_radius=16, font=font(13), fg_color=FIELD, hover_color=CHOSEN,
                             text_color=BLUE, command=lambda: bob.typed(command))

    def draw_stage(self):
        stage, k = self.stage, self.scale
        width, height = stage.winfo_width(), stage.winfo_height()
        look = (width, height, now(PAGE))
        if height < 50 or look == self.stage_look:
            return
        self.stage_look, self.ring_look, self.shown_state = look, None, None
        stage.configure(bg=now(PAGE))
        stage.delete("all")
        middle, counter = width // 2, height - round(186 * k)
        px = lambda n: -round(n * k)
        # Bob, as big as fits between the words and the counter, cut off at his belt
        chef = Image.open(paths.ASSETS / "bob_full.png").convert("RGBA").crop((123, 56, 795, 905))
        tall = max(round(120 * k), min(round(325 * k), counter - round(104 * k)))
        chef = chef.resize((chef.width * tall // chef.height, tall), Image.LANCZOS)
        chef_width = chef.width
        wall, front = kitchen(width, height, counter, k)
        self.button = (middle, counter + round(84 * k))
        size = round(92 * k)
        self.pictures = {"wall": wall, "chef": chef, "front": front}
        for name, colour in (("on", now(BLUE)), ("off", now(OFF))):
            spot = disc(size, colour)
            spot.alpha_composite(drawing("Hearing", WHITE, round(38 * k)), ((size - round(38 * k)) // 2,) * 2)
            self.pictures[name] = spot
        self.pictures = {name: ImageTk.PhotoImage(picture) for name, picture in self.pictures.items()}
        stage.create_image(0, 0, image=self.pictures["wall"], anchor="nw")
        # His face in the middle, although the sign sticks out. A little lower than the edge, so he can move up.
        self.chef_at = (middle - round(chef_width * 0.068), counter + round(8 * k))
        self.chef = stage.create_image(*self.chef_at, image=self.pictures["chef"], anchor="s")
        stage.create_image(0, 0, image=self.pictures["front"], anchor="nw")
        self.ring = stage.create_image(*self.button)
        self.spot = stage.create_image(*self.button)
        self.word = stage.create_text(middle, round(36 * k), fill=WHITE, font=("Segoe UI Semibold", px(26)))
        self.hint = stage.create_text(middle, round(60 * k), anchor="n", fill="#eaf2ff", font=(FONT, px(13)), width=width - round(44 * k), justify="center")
        self.click = stage.create_text(middle, height - round(28 * k), fill=now(SOFT), font=(FONT, px(13)))

    def move_stage(self, state):
        # The ring breathes while he waits and follows your voice while he listens. Bob bobs while he talks.
        stage, k = self.stage, self.scale
        self.phase += 0.1
        if state != self.shown_state:
            self.shown_state = state
            stage.itemconfigure(self.spot, image=self.pictures["off" if state in ("loading", "off") else "on"])
            stage.itemconfigure(self.word, text=TALK[state])
            stage.itemconfigure(self.click, text=CLICK[state])
        up = 7 * abs(math.sin(self.phase * 5)) if state == "talking" else 0
        stage.coords(self.chef, self.chef_at[0], self.chef_at[1] - round(up * k))
        beat = {"listening": 2 + 14 * bob.level, "talking": 3 + 5 * abs(math.sin(self.phase * 6))}.get(state, 3 + 1.5 * math.sin(self.phase * 1.4))
        look = (round((104 + 2 * beat) * k), state)
        if look != self.ring_look:
            self.ring_look = look
            self.ring_picture = ImageTk.PhotoImage(disc(look[0], DOTS[state], 3 * k))
            stage.itemconfigure(self.ring, image=self.ring_picture)

    def command_bar(self, page, variable=None):
        bar = ctk.CTkFrame(page, fg_color=FIELD if variable is None else CARD, corner_radius=24)
        # A field with a variable shows no hint, so only the Tasks page has one
        box = ctk.CTkEntry(bar, width=100, height=36, border_width=0, fg_color="transparent", text_color=TEXT, font=font(14),
                           placeholder_text_color=SOFT, **({"textvariable": variable} if variable else {"placeholder_text": "Type what he should do, in English or \u09ac\u09be\u0982\u09b2\u09be"}))

        def go(event=None):
            command = box.get().strip()
            if command:
                box.delete(0, "end")
                bob.typed(command)
        box.pack(side="left", fill="x", expand=True, padx=(18, 6), pady=6)
        box.bind("<Return>", go)
        ctk.CTkButton(bar, text="", image=icon("Send", WHITE, 16), width=38, height=38, corner_radius=19, fg_color=BLUE,
                      hover_color=HOVER, command=go).pack(side="right", padx=5, pady=5)
        bar.box = box
        return bar

    def draw_history(self):
        last = list(bob.history[-CHAT_SHOWN:])
        if last == self.shown_history:
            return
        self.shown_history = last
        for old in self.past.winfo_children():
            old.destroy()
        for said, answer in last:
            self.bubble(said or "...", mine=True)
            if answer:
                self.bubble(answer, mine=False)
        if not last:
            self.bubble("Hello, I am Bob. Say my name and what you need, or type it below. For example:", mine=False)
            for words in ("what time is it", "open my downloads", "\u0987\u0989\u099f\u09bf\u0989\u09ac \u0996\u09c1\u09b2\u09c7 \u09a6\u09be\u0993"):
                self.chip(self.past, words, words).pack(anchor="w", padx=(46, 0), pady=3)
        self.window.after(60, self.to_the_end)

    def to_the_end(self):
        if self.past.winfo_exists():
            self.past._parent_canvas.yview_moveto(1.0)

    def bubble(self, text, mine):
        # You on the right in blue, Bob on the left with his face
        line = ctk.CTkFrame(self.past, fg_color="transparent")
        line.pack(fill="x", padx=(4, 8), pady=(10 if mine else 3, 2))
        look = dict(fg_color=BLUE, text_color=ON) if mine else dict(fg_color=FIELD, text_color=TEXT)
        if not mine:
            ctk.CTkLabel(line, text="", image=self.small_face).pack(side="left", anchor="n", padx=(0, 8), pady=3)
        ctk.CTkLabel(line, text=text[:400], font=font(14), corner_radius=16, wraplength=300, justify="left", **look).pack(
            side="right" if mine else "left", ipadx=3, ipady=8)

    # ---- all tasks ----

    def all_tasks(self, page):
        self.heading(page, f"{len(skills.SKILLS)} tasks", "Say \u201cBob\u201d first, or click a line and send it.")
        top = ctk.CTkFrame(page, fg_color=CARD, corner_radius=22)
        top.pack(fill="x", padx=(28, 20), pady=(0, 12))
        self.wanted = ctk.StringVar()
        ctk.CTkLabel(top, text="", image=icon("Search", SOFT, 16)).pack(side="left", padx=(18, 6))
        search = ctk.CTkEntry(top, textvariable=self.wanted, height=36, border_width=0, fg_color="transparent", text_color=TEXT, font=font(14))
        search.pack(side="left", fill="x", expand=True, pady=4)
        search.after(100, search.focus_set)
        self.found = ctk.CTkLabel(top, text="", font=font(12), text_color=SOFT)
        self.found.pack(side="right", padx=18)
        self.chosen = ctk.StringVar()
        self.bar = self.command_bar(page, self.chosen)
        self.bar.pack(side="bottom", fill="x", padx=(28, 20), pady=(12, 18))
        body = ctk.CTkFrame(page, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=(22, 20))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self.groups = ctk.CTkScrollableFrame(body, fg_color="transparent", width=186, corner_radius=0,
                                             scrollbar_button_color=LINE, scrollbar_button_hover_color=LIGHT)
        self.groups.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        self.group, self.group_keys = "Everything", {}
        for name in ("Everything", *dict.fromkeys(s.group for s in skills.SKILLS)):
            key = ctk.CTkButton(self.groups, text=name, anchor="w", height=34, corner_radius=10, font=font(13),
                                fg_color="transparent", hover_color=CHOSEN, text_color=TEXT,
                                command=lambda n=name: self.pick_group(n))
            key.pack(fill="x", pady=1)
            self.group_keys[name] = key
        frame = ctk.CTkFrame(body, fg_color=CARD, corner_radius=16)
        frame.grid(row=0, column=1, sticky="nsew")
        # One text field for all lines: hundreds of little widgets would be slow and heavy
        self.sheet = tk.Text(frame, bd=0, highlightthickness=0, wrap="word", cursor="arrow", padx=16, pady=8,
                             spacing1=2, spacing3=2, takefocus=0)
        roll = ctk.CTkScrollbar(frame, command=self.sheet.yview, button_color=LINE, button_hover_color=LIGHT)
        self.sheet.configure(yscrollcommand=roll.set, state="disabled")
        roll.pack(side="right", fill="y", padx=(0, 6), pady=10)
        self.sheet.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=8)
        self.sheet.bind("<Motion>", self.point)
        self.sheet.bind("<Leave>", lambda event: self.sheet.tag_remove("under", "1.0", "end"))
        self.sheet.bind("<Button-1>", self.take)
        self.wanted.trace_add("write", lambda *_: self.fill_sheet())
        self.pick_group("Everything")

    def pick_group(self, name):
        self.group = name
        for other, key in self.group_keys.items():
            key.configure(fg_color=CHOSEN if other == name else "transparent", text_color=BLUE if other == name else TEXT)
        self.fill_sheet()

    def fill_sheet(self):
        sheet, wanted = self.sheet, self.wanted.get().lower().split()
        scale = ctk.ScalingTracker.get_widget_scaling(self.bar) if hasattr(ctk, "ScalingTracker") else 1
        size = lambda n: -round(n * scale)  # below zero: pixels
        sheet.configure(state="normal", bg=now(CARD), fg=now(TEXT))
        sheet.tag_configure("group", font=(FONT, size(12), "bold"), foreground=now(BLUE), spacing1=round(14 * scale), spacing3=round(4 * scale))
        sheet.tag_configure("say", font=(FONT, size(14)), foreground=now(TEXT), lmargin1=8, lmargin2=8, spacing1=round(5 * scale))
        sheet.tag_configure("about", font=(FONT, size(12)), foreground=now(SOFT), lmargin1=8, lmargin2=8, spacing3=round(5 * scale))
        sheet.tag_configure("under", background=now(FIELD))
        sheet.delete("1.0", "end")
        self.lines, group, count = {}, None, 0
        order = {name: n for n, name in enumerate(self.group_keys)}
        for one in sorted(skills.SKILLS, key=lambda s: order[s.group]):
            if self.group not in ("Everything", one.group):
                continue
            text = f"{one.say} {one.about} {one.group}".lower()
            if not all(word in text for word in wanted):
                continue
            if one.group != group:
                group = one.group
                sheet.insert("end", group + "\n", "group")
            self.lines[int(sheet.index("end-1c").split(".")[0])] = one.say
            sheet.insert("end", one.say, "say")
            sheet.insert("end", f"   {one.about}\n", ("about",))
            count += 1
        if not count:
            sheet.insert("end", "Nothing with these words. He can still open any app or folder by its name.", "about")
        sheet.configure(state="disabled")
        self.found.configure(text=f"{count} shown")

    def line_at(self, event):
        return int(self.sheet.index(f"@{event.x},{event.y}").split(".")[0])

    def point(self, event):
        line = self.line_at(event)
        self.sheet.tag_remove("under", "1.0", "end")
        if line in self.lines:
            self.sheet.tag_add("under", f"{line}.0", f"{line + 1}.0")
        self.sheet.configure(cursor="hand2" if line in self.lines else "arrow")

    def take(self, event):
        say = self.lines.get(self.line_at(event))
        if say:
            self.chosen.set(say.split("\u2026")[0])  # after "Play" your own words come
            self.bar.box.focus_set()
            self.bar.box.icursor("end")
        return "break"

    # ---- lists ----

    def lists(self, page):
        self.heading(page, "Lists and reminders")
        room = self.card(page, "Add to the list", below=True)
        self.new = ctk.StringVar()
        box = self.entry(room, self.new, 430)
        box.pack(side="left")
        box.bind("<Return>", lambda event: self.add())
        self.push(room, "Add", self.add, width=80).pack(side="left", padx=10)
        self.list_room = ctk.CTkFrame(page, fg_color="transparent")
        self.list_room.pack(fill="x")
        self.shown_lists = None

    def add(self):
        text = self.new.get().strip()
        if text:
            with tasks.lock:
                tasks.todo.append(text)
                tasks.save()
            self.new.set("")

    def draw_lists(self):
        with tasks.lock:
            lists = list(tasks.todo), [(r["at"], r["text"], r.get("timer", False)) for r in tasks.reminders]
        if lists == self.shown_lists:
            return
        self.shown_lists = lists
        for old in self.list_room.winfo_children():
            old.destroy()
        self.boxes.pop(self.list_room, None)

        def row(title, hint, button, action):
            self.push(self.card(self.list_room, title, hint), button, action, quiet=True, width=80).pack()

        def drop(kind, thing):
            with tasks.lock:
                if kind == "todo" and thing in tasks.todo:
                    tasks.todo.remove(thing)
                elif kind == "time":
                    tasks.reminders[:] = [r for r in tasks.reminders if (r["at"], r["text"]) != thing]
                tasks.save()
        for text in lists[0]:
            row(text, "", "Done", lambda t=text: drop("todo", t))
        for at, text, timer in lists[1]:
            row("Timer" if timer else text, time.strftime("%a %d %b, %H:%M", time.localtime(at)), "Cancel",
                lambda a=at, t=text: drop("time", (a, t)))
        if not any(lists):
            ctk.CTkLabel(self.list_room, text='Nothing here yet. Say "Hey Bob, add milk to my list".',
                         font=font(13), text_color=SOFT).pack(anchor="w", padx=32, pady=10)

    # ---- settings ----

    def hearing(self, page):
        self.heading(page, "Hearing")
        self.section(page)
        self.switch(page, "wake", 'Listen for "Hey Bob"', "Just \u201cBob\u201d is enough. Until he hears it, only a tiny listener is awake.")
        self.switch(page, "print_screen", "Print Screen key to talk", "Press, speak, press again.")
        self.card(page, "Quit Bob", "Press Ctrl + Alt + B, or say \u201cquit Bob\u201d. He closes completely and takes no memory.")
        self.microphone_card(page)
        self.section(page, "While he listens")
        room = self.card(page, "How long he waits", 'Time for your command after "Hey Bob".')
        self.wait = ctk.IntVar(value=self.values["wait"])
        self.slider(room, self.wait, 3, 60, " s")
        room = self.card(page, "Let go of his ears", "They need memory while they work. Sooner: less memory. Later: quicker answers.")
        self.rest = ctk.StringVar(value=min(RESTS, key=lambda k: abs(RESTS[k] - self.values["rest"])))
        self.menu(room, self.rest, list(RESTS))
        self.section(page, "What he understands")
        have = "" if ear.there(ear.BANGLA) else " Downloads 87 MB, once."
        self.switch(page, "bangla", "Bangla commands", "Short commands like Bob \u0987\u0989\u099f\u09bf\u0989\u09ac. The list is under Tasks." + have)
        have = "" if ear.there(ear.BIG) else " Downloads 460 MB, once."
        self.switch(page, "big_ear", "Big ears", "Understands names and song titles better, but needs over 1 GB of memory while he listens." + have)

    def microphone_card(self, page):
        room = self.card(page, "Microphone", "Speak: the bar should move.")
        try:
            names = list(bob.microphones())
        except Exception as error:
            print("Could not list microphones:", error)
            names = []
        self.microphone = ctk.StringVar(value=self.values["microphone"] or "Windows default")
        self.menu(room, self.microphone, ["Windows default", *names], 290)
        self.meter = ctk.CTkProgressBar(room, width=290, height=8, progress_color=BLUE, fg_color=FIELD)
        self.meter.set(0)
        self.meter.pack(pady=(10, 0))

    def chosen_microphone(self):
        name = self.microphone.get()
        return "" if name == "Windows default" else name

    def voice_page(self, page):
        self.heading(page, "Voice")
        room = self.card(page, "Volume")
        self.volume = ctk.IntVar(value=self.values["volume"])
        self.slider(room, self.volume, 0, 100, "%")
        self.push(room, "Test", self.test, quiet=True, width=64).pack(side="left", padx=(8, 0))
        room = self.card(page, "Your voice lines", "Put all your sound files in this folder at once if they are named after their words, like \u201cYes sir.wav\u201d. With other names, sort them into the subfolders: Greetings, Done and so on.")
        self.push(room, "Open folder", self.open_voice, width=110).pack()
        self.lines = ctk.CTkLabel(room, text="", font=font(12), text_color=SOFT)
        self.lines.pack(pady=(4, 0))
        self.counted = 0.0
        self.switch(page, "greeting", "Greet me when he starts")
        self.switch(page, "whisper", "Whisper mode", "No voice and no beeps. He does everything and writes his answers. Or say \u201cBob, whisper mode\u201d.")

    def open_voice(self):
        try:
            bob.make_voice_folders()
            os.startfile(bob.VOICE[0])
        except OSError as error:
            self.lines.configure(text=f"Could not open it:\n{str(error)[:60]}")

    def count_lines(self):
        files = bob.voice_files()
        ready = sum(bob._voice_path(line, files).exists() for line in bob.jobs.ALL_REPLIES)
        self.lines.configure(text=f"{ready} of {len(bob.jobs.ALL_REPLIES)} ready")

    def phone_page(self, page):
        self.heading(page, "Phone", "Talk to Bob from your phone, on your home Wi-Fi. He can stay closed: Smooth wakes him.")
        room = self.card(page, "Add a phone", "Shows a code to scan with the Bob app.")
        self.push(room, "Show a code", self.new_phone, width=120).pack()
        self.phone_room = ctk.CTkFrame(page, fg_color="transparent")
        self.phone_room.pack(fill="x")
        self.looked = 0.0
        self.draw_phones()

    def new_phone(self):
        try:
            code = phone.add()
        except OSError as error:
            print("Could not save the code:", error)
            code = "Could not save it"
        self.hide_from_streams(True)
        self.draw_phones(code)
        self.window.after(phone.CODE_LASTS * 1000, lambda: self.window.winfo_exists() and self.code == code and self.draw_phones())

    def hide_from_streams(self, on):
        # While a code is shown, screenshots and streams (Discord, OBS) do not see this window
        if paths.WINDOWS:
            import ctypes
            ctypes.windll.user32.SetWindowDisplayAffinity(ctypes.windll.user32.GetParent(self.window.winfo_id()), 0x11 if on else 0)

    def draw_phones(self, code=""):
        for old in self.phone_room.winfo_children():
            old.destroy()
        self.boxes.pop(self.phone_room, None)
        self.code = code
        if not code:
            self.hide_from_streams(False)
        if code:
            room = self.card(self.phone_room, "Scan this", "In the Bob app tap \u201cScan\u201d and point the phone at it. It works once, for ten minutes. Streams cannot see it.", below=True)
            if "-" in code:
                ticket = phone.ticket(code)
                ctk.CTkLabel(room, text="", image=ctk.CTkImage(phone.picture(ticket), size=(210, 210))).pack(side="left")
                side = ctk.CTkFrame(room, fg_color="transparent")
                side.pack(side="left", padx=24)
                ctk.CTkLabel(side, text="No camera? Copy it, send it to your phone\nand tap \u201cPaste\u201d in the app.", font=font(13), text_color=SOFT, justify="left").pack(anchor="w")

                def copy():
                    self.window.clipboard_clear()
                    self.window.clipboard_append(ticket)
                    button.configure(text="Copied")
                button = self.push(side, "Copy", copy, quiet=True)
                button.pack(anchor="w", pady=(8, 16))
                ctk.CTkLabel(side, text=f"Or type it: {code}\nThis PC is {phone.address() or 'unknown'}", font=font(12), text_color=SOFT, justify="left").pack(anchor="w")
            else:
                ctk.CTkLabel(room, text=code, font=font(16), text_color=TEXT).pack(anchor="w")

        def drop(key):
            phone.remove(key)
            self.draw_phones()
        phones = self.shown_phones = phone.phones()
        for key, name in phones:
            self.push(self.card(self.phone_room, name, "Can give Bob commands."), "Remove", lambda k=key: drop(k), quiet=True, width=80).pack()
        if not phones:
            ctk.CTkLabel(self.phone_room, text="No phone yet, so nothing on your network can reach him.", font=font(13), text_color=SOFT).pack(anchor="w", padx=32, pady=10)

    def system(self, page):
        self.heading(page, "System")
        self.look = ctk.StringVar(value=LOOKS.get(self.values["look"], LOOKS["auto"]))
        self.menu(self.card(page, "Look of this window"), self.look, list(LOOKS.values()), 180)
        self.startup = ctk.BooleanVar(value=bool(autostart.current()))
        self.toggle(self.card(page, "Open when Windows starts", "Also ends the wait Windows gives your startup apps."), self.startup)
        self.switch(page, "popup", "Come up when I call him", "When you say only \u201cBob\u201d or \u201cBob, come up\u201d. Other commands run without him.")
        self.switch(page, "button", "Show Bob's round button", "Only comes out when he is not on the bar of Smooth Bocchita Edition.")
        self.section(page, "Browser, videos and game")
        self.browser = ctk.StringVar(value=BROWSERS.get(self.values["main_browser"], BROWSERS["windows"]))
        self.menu(self.card(page, "Browser", "For the English commands. The Bangla ones always open in Edge."), self.browser, list(BROWSERS.values()), 210)
        self.video = ctk.StringVar(value=VIDEOS.get(self.values["video"], VIDEOS["full"]))
        self.menu(self.card(page, "Videos open", "Over a game he always takes the small corner. Or say \u201cplay ... in a window\u201d."),
                  self.video, list(VIDEOS.values()), 180)
        self.city = ctk.StringVar(value=prayer.city(self.values["city"]) or NO_CITY)
        self.menu(self.card(page, "Your city", "For the prayer times."), self.city, list(prayer.CITIES), 180)
        room = self.card(page, "Your game", 'For "Open the game" and "Close the game".', True)
        self.game = ctk.StringVar(value=self.values["game"])
        self.entry(room, self.game, 440).pack(side="left")
        self.push(room, "Browse", self.browse, quiet=True).pack(side="left", padx=10)
        self.section(page, "This PC")
        self.weight = ctk.CTkLabel(self.card(page, "Memory"), text=weigh(), font=font(13), text_color=SOFT)
        self.weight.pack()
        self.weighed = time.time()
        self.push(self.card(page, "Remove Bob", "Deletes him, his models, voices, chat, notes and settings from this PC."),
                  "Remove", self.app.remove_bob, quiet=True).pack()

    # ---- actions ----

    def show(self, name):
        if name not in self.pages:  # made when it is first opened, so the window is there at once
            if name in ("Talk", "Tasks"):
                page = ctk.CTkFrame(self.window, fg_color=PAGE, corner_radius=0)
            else:
                page = ctk.CTkScrollableFrame(self.window, fg_color=PAGE, corner_radius=0,
                                              scrollbar_button_color=LINE, scrollbar_button_hover_color=LIGHT)
            self.pages[name] = page
            self.builders[name](page)
        for other, page in self.pages.items():
            if other != name:
                page.grid_forget()
        for other, tab in self.tabs.items():
            chosen = other == name
            tab.configure(fg_color=CHOSEN if chosen else "transparent", text_color=BLUE if chosen else TEXT,
                          image=self.icons[other][chosen], font=font(14, "bold" if chosen else "normal"))
        self.pages[name].grid(row=0, column=1, sticky="nsew")
        if name in SAVED:
            self.foot.grid(row=1, column=1, sticky="ew")
        else:
            self.foot.grid_forget()
        self.on = name

    def browse(self):
        path = filedialog.askopenfilename(parent=self.window, title="Choose your game",
                                          filetypes=[("Programs", "*.exe"), ("All files", "*.*")])
        if path:
            self.game.set(path)

    def test(self):
        # Plays a saved reply at the volume on the slider
        if bob.state != "idle" or bob.speaking.is_set():
            return
        bob.volume = self.volume.get() / 100
        threading.Thread(target=bob.speak, args=(bob.jobs.DONE[0], True), daemon=True).start()

    def save(self):
        # Only the pages that were opened can have changed
        new = {key: box.get() for key, box in self.checks.items()}
        if "Voice" in self.pages:
            new.update(volume=self.volume.get())
        if "Hearing" in self.pages:
            new.update(wait=self.wait.get(), rest=RESTS[self.rest.get()], microphone=self.chosen_microphone())
        if "System" in self.pages:
            new.update(game=self.game.get().strip(), look=next(k for k, v in LOOKS.items() if v == self.look.get()),
                       city="" if self.city.get() == NO_CITY else self.city.get(),
                       main_browser=next(k for k, v in BROWSERS.items() if v == self.browser.get()),
                       video=next(k for k, v in VIDEOS.items() if v == self.video.get()))
        self.app.values.update(new)
        try:
            settings.save(self.app.values)
        except OSError as error:
            self.message.configure(text=f"Could not save: {error}")
            return
        self.app.apply()
        ctk.set_appearance_mode({"light": "light", "dark": "dark"}.get(self.app.values["look"], "system"))
        paint_title_bar(self.window)
        if "Tasks" in self.pages:
            self.fill_sheet()
        try:
            if "System" in self.pages and (self.startup.get() or autostart.current()):
                autostart.set_on(self.startup.get())
        except (ImportError, OSError) as error:
            self.message.configure(text=f"Saved, but Windows startup did not change: {error}")
            return
        self.message.configure(text="Saved.")

    def update(self):
        state = bob.current_state()
        self.status.configure(text=WORDS[state] + (" \u00b7 whisper" if bob.whisper else " \u00b7 quiet" if bob.jobs.quiet else ""))
        if ear.progress:
            self.status.configure(text="Downloading his ears")
        if self.on == "Talk":
            self.draw_stage()
            if self.stage_look:
                self.move_stage(state)
                self.stage.itemconfigure(self.hint, text=ear.progress and f"Downloading his ears: {ear.progress}" or bob.problem[:110] or {
                    "loading": "One moment.", "listening": "Say what you need.", "talking": "", "off": ""}.get(
                    state, "Say \u201cBob\u201d and what you need,\nin English or \u09ac\u09be\u0982\u09b2\u09be."
                    if bob.wake_on else "Click the button, or press\nthe Print Screen key."))
            self.draw_history()
        elif self.on in ("Hearing", "Setup"):
            self.meter.set(bob.level)
        elif self.on == "Lists":
            self.draw_lists()
        elif self.on == "Voice" and time.time() - self.counted > 2:
            self.counted = time.time()
            self.count_lines()
        elif self.on == "Phone" and time.time() - self.looked > 1:
            self.looked = time.time()
            if phone.phones() != self.shown_phones:  # the phone has used the code
                self.draw_phones()
        elif self.on == "System" and time.time() - self.weighed > 3:
            self.weighed = time.time()
            self.weight.configure(text=weigh())



def weigh():
    # How much memory he takes right now
    try:
        import psutil
        size = lambda process: round(process.memory_info().rss / 2**20)
        me = psutil.Process()
        ears = sum(size(p) for p in me.children())
        return f"{size(me)} MB" + (f", and {ears} MB for his ears until they rest" if ears else ", his ears are resting")
    except Exception:
        return ""
