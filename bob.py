# BOB - say "Hey Bob", or press Print Screen, speak, press it again.
# This file is the engine; ui.py draws the windows. Start with start_bob.pyw.

import json
import os
import queue
import random
import re
import threading
import time
import wave

import numpy as np
import sounddevice as sd

import bangla
import ear
import jobs
import paths
import skills
import tasks

# The big parts (speech) are loaded where they are first needed.
# Loading them here would keep Bob's window from showing for seconds.

RATE = 16000                 # sound quality the ear expects
PRINT_SCREEN = 0x2C          # Windows code of the Print Screen key
PAUSE = RATE * 2 * 4 // 10   # 0.4 seconds of quiet, counted in bytes (2 per sample)
KEY_B, CTRL, ALT = 0x42, 0x11, 0x12  # Ctrl + Alt + B closes Bob
END_QUIET = RATE * 2 * 7 // 10  # "Hey Bob": this much quiet ends your sentence
AWAKE_SECONDS = 10           # time to give a command after only saying "Hey Bob"
WAKE = re.compile(r"^\W*(?:(?:hey|hay|hi|ok|okay|a)\W+)?(?:bob|bobby|bobb|bop)\b\W*"
                  r"|^\W*(?:hey|hi)\W+(?:pop|bub|bab|rob)\b\W*", re.IGNORECASE)

VOICE_RATE = 24000           # sound quality of BOB's voice

VOICE = paths.HOME / "voice", paths.DATA / "voice"  # your voice lines, named after their words or sorted into the subfolders of jobs.KINDS
SOUNDS = (".wav", ".mp3", ".flac")

recordings = queue.Queue()   # finished recordings waiting to be understood
stop_talking = threading.Event()
mic_lock = threading.Lock()
mic_on = False
mic_sound = bytearray()
just_before = bytearray()    # the last 0.3 s, so your first word is not cut off
hearing = ear.Ear()          # speech to words, a process that is only there while it is needed
called = False               # "Hey Bob" was heard, the sentence is still going on
fresh = bytearray()          # what the "Hey Bob" listener has not heard yet
speaker = None               # sound output, opened before it is needed
last_line = None             # the sound file he played last
around = bytearray()         # what the mic hears while waiting for "Hey Bob"
speaking = threading.Event()
wake_on = True               # the settings window changes these
print_screen_on = True
greeting_on = True
volume = 1.0                 # how loud BOB talks, 0 to 1
microphone = ""              # "" = the Windows default microphone
awake_until = 0.0
show = None                  # ui.py puts "write this on the screen" here
whisper = False              # whisper mode: no voice and no beeps, he only writes
said = answer = ""           # for the pop-up: what you said last, and what he answered
turn = 0.0                   # when that began
come_up = False              # you called only him: "Bob", or "Bob, come up"
must_show = False            # whisper mode: an answer you have to read, so the pop-up comes up for it
show_until = 0.0             # how long his answer stays up
thinking = False             # he is working out what you said, or doing it
state = "loading"            # loading, idle, listening, talking or off
problem = ""                 # why BOB stopped, if he did
level = 0.0                  # how loud the mic hears right now, 0 to 1
restart_mic = threading.Event()


def apply(values):
    # Takes the choices from the settings window
    global wake_on, print_screen_on, greeting_on, volume, microphone, AWAKE_SECONDS
    wake_on = values["wake"]
    print_screen_on = values["print_screen"]
    greeting_on = values["greeting"]
    set_whisper(values["whisper"])
    volume = values["volume"] / 100
    AWAKE_SECONDS = values["wait"]
    jobs.GAME_PATH = values["game"]
    jobs.BROWSER, jobs.VIDEO = values["main_browser"], values["video"]
    hearing.rest = values["rest"]
    if values["big_ear"] != hearing.big or values["bangla"] != hearing.bangla:
        hearing.big, hearing.bangla = values["big_ear"], values["bangla"]
        threading.Thread(target=change_ear, daemon=True).start()
    if values["microphone"] != microphone:
        microphone = values["microphone"]
        restart_mic.set()


def set_whisper(on):
    global whisper
    whisper = on
    if on:
        stop_talking.set()  # at once, also in the middle of a word


def new_turn(words=""):
    # The pop-up starts with an empty bubble
    global said, answer, turn, show_until, must_show, come_up
    said, answer, turn, show_until, must_show, come_up = words, "", time.time(), 0.0, False, False


def put_up(text, seconds=0):
    # In the bubble of the pop-up, long enough to read it
    global answer, show_until
    if text and text not in answer.split("\n"):
        answer = f"{answer}\n{text}".strip()
    show_until = max(show_until, time.time() + (seconds or min(12, 2.5 + len(answer) / 16)))


def stop_listening():
    # You sent him away before you said anything
    global called, awake_until, mic_on
    with mic_lock:
        called, awake_until, mic_on = False, 0.0, False
        around.clear()


def change_ear():
    # The other model: downloaded if it is not there yet, used from the next command on
    try:
        for name in ear.needed(hearing.big, hearing.bangla):
            ear.download(name)
    except Exception as error:
        print("Could not get the other ear:", error)
        hearing.big, hearing.bangla = False, ear.there(ear.BANGLA) and hearing.bangla
    hearing.stop()


def louder_or_quieter(sound):
    if volume >= 1:
        return sound
    return (np.frombuffer(sound, dtype=np.int16) * volume).astype(np.int16).tobytes()


def ears_ready():
    # False before the first start, when the speech models still have to be downloaded
    return ear.ready(hearing.big, hearing.bangla)


def current_state():
    if state in ("loading", "off"):
        return state
    if speaking.is_set():
        return "talking"
    if mic_on or called or time.time() < awake_until:
        return "listening"
    return "idle"


def talk_button():
    # The button: listen for one command, without "Hey Bob"
    global awake_until
    if state != "idle":
        return
    if mic_on:
        toggle_mic()
        return
    stop_talking.set()
    with mic_lock:
        around.clear()
    hearing.wake()
    awake_until = 0.0 if time.time() < awake_until else time.time() + AWAKE_SECONDS
    beep(1200 if awake_until else 700)


def _plain(name):
    # "03 - yes, sir" and "Yes sir" are the same line
    return re.sub(r"[\W_]", "", spoken_words(name).lower()).lstrip("0123456789")


def voice_files():
    # All your voice lines: (by their words, by the subfolder they are in)
    named, sorted_in = {}, {}
    for top in VOICE:
        for file in sorted(top.rglob("*")):
            if file.suffix.lower() not in SOUNDS:
                continue
            kind = next((k for k in jobs.KINDS if k.lower() in map(str.lower, file.relative_to(top).parts[:-1])), "")
            named.setdefault((kind, _plain(file.stem)), file)
            if kind:
                sorted_in.setdefault(kind, []).append(file)
    return named, sorted_in


def _voice_path(text, files=None):
    # A file named after the words comes first, then any file in the subfolder for this kind of line
    named, sorted_in = files or voice_files()
    words, kind = _plain(text), jobs.kind_of(text)
    exact = named.get((kind, words)) or named.get(("", words))
    if exact:
        return exact
    files = sorted_in.get(kind, [])
    own = {_plain(line) for line in jobs.KINDS.get(kind, ("", ()))[1]}
    files = [f for f in files if _plain(f.stem) not in own] or files
    if files:
        return random.choice([f for f in files if f != last_line] or files)
    return VOICE[0] / ("".join(c for c in spoken_words(text) if c.isalnum() or c == " ").strip() + ".wav")


def make_voice_folders(top=VOICE[0]):
    # A subfolder for each kind of line, with a note of what goes there
    for kind, (when, lines) in jobs.KINDS.items():
        (top / kind).mkdir(parents=True, exist_ok=True)
        note = f"{kind}\n\nBob plays these {when}.\nAny file name works: WAV, MP3 or FLAC. With more than one file he changes between them.\n\n"
        note += "What he says here himself:\n" + "".join(f"- {spoken_words(line)}\n" for line in lines)
        (top / kind / "What goes here.txt").write_text(note, encoding="utf-8")


def _load_voice(text):
    # Reading it from the disk takes no time worth the memory
    global last_line
    import miniaudio
    last_line = _voice_path(text)
    sound = miniaudio.decode(last_line.read_bytes(), miniaudio.SampleFormat.SIGNED16, 1, VOICE_RATE)
    return _trim(sound.samples.tobytes())


def _trim(sound):
    # Cuts the silence before the first word, so the reply is heard sooner
    samples = np.frombuffer(sound, dtype=np.int16).astype(np.int32)
    loud = np.flatnonzero(np.abs(samples) > 100)
    if not loud.size:
        return sound
    return sound[max(0, int(loud[0]) - VOICE_RATE // 50) * 2:]  # keep 20 ms


def open_speaker():
    # Opening the sound device is slow, so it is done before the next reply
    global speaker
    try:
        speaker = sd.RawOutputStream(samplerate=VOICE_RATE, channels=1,
                                     dtype="int16", latency="low")
    except Exception as error:
        speaker = None  # try again when there is something to say
        print("Sound device error:", error)


def play_line(text):
    global speaker
    sound = _load_voice(text)
    stream, speaker = speaker, None
    if stream is not None:
        try:
            stream.start()  # fails if the device went away since it was opened
        except Exception:
            stream.close()
            stream = None
    if stream is None:
        stream = sd.RawOutputStream(samplerate=VOICE_RATE, channels=1,
                                    dtype="int16", latency="low")
    with stream as output:  # starts it now, closes it after the last word
        for at in range(0, len(sound), 4800):  # small pieces, so the key can cut in
            if not stop_talking.is_set():
                output.write(louder_or_quieter(sound[at:at + 4800]))
    open_speaker()  # ready for next time


def spoken_words(text):
    return re.sub(r"\[[^\]]*\]\s*", "", text)  # without the [voice directions]


def write(text):
    # What he does not say aloud can be read: in his bubble, on the Smooth bar or as a notification of Windows
    global must_show
    plain = isinstance(text, skills.Shown) or text in jobs.PLAIN
    text = " ".join(spoken_words(text).split())
    if text:
        must_show = must_show or whisper and not plain
        put_up(text)
        if show:
            show(text)


mouth = threading.RLock()    # one voice at a time


def speak(text, even_if_quiet=False):
    # In his own voice or not at all: what has no saved line is shown instead.
    print("BOB:", spoken_words(text))
    if whisper or jobs.quiet and not even_if_quiet:
        return write(text)  # you told him to be silent: he still does the job
    if not _voice_path(text).exists():
        # The usual replies are only written. What you asked for, like the time, he comes up to show.
        return write(text) if text in jobs.ALL_REPLIES else show_up(text)
    put_up(" ".join(spoken_words(text).split()))
    with mouth:
        _speak(text)


def show_up(text):
    # There is no saved line for it, like the time or a reminder: he comes up, shows it and says a short line that is saved
    global must_show
    must_show = True
    put_up(" ".join(spoken_words(text).split()), 8)
    line = jobs.tasks.REMINDER if text.startswith(jobs.tasks.REMINDER[:-1]) else jobs.SHOT_OPEN
    if _voice_path(line).exists():
        with mouth:
            _speak(line)


def _speak(text):
    speaking.set()  # so BOB does not hear himself
    with mic_lock:
        if not mic_on:  # never talk over a new recording
            stop_talking.clear()
    try:
        play_line(text)
    except Exception as error:
        print("Could not play it:", error)
        write(text)
    finally:
        time.sleep(0.2)
        with mic_lock:
            around.clear()
        speaking.clear()


def beep(pitch):
    if whisper:
        return
    try:
        import winsound
    except ImportError:
        return
    threading.Thread(target=winsound.Beep, args=(pitch, 90), daemon=True).start()


def toggle_mic():
    global mic_on
    with mic_lock:
        mic_on = not mic_on
        if mic_on:
            stop_talking.set()  # BOB goes quiet so you can talk
            hearing.wake()
            mic_sound[:] = just_before
            around.clear()
            print("Listening... (Print Screen to finish)")
            beep(1200)
        else:
            recordings.put(bytes(mic_sound))
            print("Got it.")
            beep(700)


def mic_callback(data, frames, time_info, status):
    global level
    samples = np.frombuffer(bytes(data), dtype=np.int16)
    level = min(1.0, float(np.abs(samples.astype(np.int32)).max(initial=0)) / 12000)
    with mic_lock:
        if not mic_on:
            if (wake_on or called or time.time() < awake_until) and not speaking.is_set():
                around.extend(bytes(data))
                fresh.extend(bytes(data))
            just_before.extend(bytes(data))
            del just_before[:-RATE * 2 * 3 // 10]
        elif len(mic_sound) < RATE * 2 * 60:  # one minute at most
            mic_sound.extend(bytes(data))


def keep_recording(sound):
    # Play this file to hear exactly what BOB heard
    try:
        with wave.open(str(paths.DATA / "last_recording.wav"), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(sound)
    except OSError as error:
        print("Could not keep the recording:", error)


def to_audio(sound):
    return np.frombuffer(sound, dtype=np.int16).astype(np.float32) / 32768


def even_out(audio):
    # A quiet or far away voice is made as loud as a near one, so the ear understands it better.
    # The low hum of a fan or a desk is taken out first.
    if audio.size < 400:
        return audio
    audio = audio - np.convolve(audio, np.ones(161, dtype=np.float32) / 161, mode="same")
    pieces = audio[:audio.size // 400 * 400].reshape(-1, 400)
    loud = float(np.percentile(np.sqrt((pieces ** 2).mean(axis=1)), 90))
    if loud < 0.0015:  # as good as silence: do not blow up the noise
        return audio
    gain = min(12.0, max(1.0, 0.09 / loud))
    return np.tanh(audio * gain).astype(np.float32) if gain > 1 else audio


def understand(sound):
    if len(sound) < RATE // 2:  # shorter than a quarter second
        return ""
    return hearing.transcribe(even_out(to_audio(sound)))


def listen_ahead(guess):
    # Still recording, but you paused: start understanding before the key press.
    # A guess is (the sound it was made from, the words heard in it).
    with mic_lock:
        if not mic_on:
            return guess
        if len(mic_sound) > RATE * 2 * 10:  # long dictation: don't guess
            return guess
        sound = bytes(mic_sound)
    covered = len(guess[0]) if guess and sound.startswith(guess[0]) else 0
    end = ear.speech_end(sound)
    if end > covered and len(sound) - end >= PAUSE:
        return sound, understand(sound)
    return guess


def finish(sound, guess):
    # Use the guess only if it is this recording and you said nothing after it
    if guess and sound.startswith(guess[0]) and ear.speech_end(sound, 0.25) <= len(guess[0]):
        return guess[1]
    return understand(sound)


one_at_a_time = threading.RLock()  # a typed command and a spoken one do not mix
HISTORY_FILE = paths.DATA / "history.json"
HISTORY_LENGTH = 100         # how many he remembers


def load_history():
    # [[what you said, what Bob answered], ...], oldest first
    try:
        return [[str(said), str(answer)] for said, answer in json.loads(HISTORY_FILE.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        return []


history = load_history()     # for the chat in the window


def remember(said, answer):
    history.append([said, answer])
    del history[:-HISTORY_LENGTH]
    save_history()


def forget_history():
    history.clear()
    save_history()


def save_history():
    try:
        HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False), encoding="utf-8")
    except OSError as error:
        print("Could not save the chat:", error)


def handle(heard):
    with one_at_a_time:
        _handle(heard)


def in_english(command):
    if re.search("[\u0980-\u09ff]", command):  # Bangla letters
        return bangla.understand(re.sub(r"^\W*(?:hey )?bob\b\W*", "", command, flags=re.IGNORECASE))[0] or command
    return command


def from_phone(command):
    # Does it, and gives the answer back to be read on the phone. Nothing is said aloud at the PC.
    with one_at_a_time:
        jobs.from_afar = True  # no calculator in front of your film
        try:
            answers = work_out(in_english(command))
        finally:
            jobs.from_afar = False
    return " ".join(filter(None, map(spoken_words, answers))) or "Done."


def apply_quietly(values):
    # For the small Bob: only what matters without a microphone
    global whisper, volume
    whisper, volume = values["whisper"], values["volume"] / 100
    jobs.GAME_PATH = values["game"]
    jobs.BROWSER, jobs.VIDEO = values["main_browser"], values["video"]


def typed(command):
    command = in_english(command)
    # A command from the window. On a thread of its own, so the window goes on.
    def work():
        with_com()
        handle(command)
    threading.Thread(target=work, daemon=True).start()


def with_com():
    try:
        import comtypes  # Windows volume control needs this in every thread
        comtypes.CoInitialize()
    except (ImportError, OSError):
        pass


def _handle(heard):
    global awake_until, thinking
    new_turn(heard)
    thinking = True
    try:
        _do(heard)
    finally:
        thinking = False


def work_out(heard):
    # Does what you said and gives all his answers. Both go into the chat.
    try:
        if jobs.waiting_for_claude:
            answers = [jobs.ask_claude(heard)]
        else:
            answers = jobs.run_all(jobs.clean(heard))
    except Exception as error:
        print("Error:", error)
        answers = [jobs.FAILED]
    answers = [jobs.UNKNOWN if answer is None else answer for answer in answers]
    remember(jobs.clean(heard), " ".join(filter(None, map(spoken_words, answers))))
    return answers


def _do(heard):
    global awake_until
    awake_until = 0.0
    answers = work_out(heard)
    for answer in answers:
        if isinstance(answer, skills.Shown):
            print("BOB, written:", answer)
            write(answer)
        elif answer:  # "" means: say nothing
            speak(answer)
    if jobs.waiting_for_claude or jobs.maybe:  # "Did you mean ...?" You can answer without his name
        awake_until = time.time() + AWAKE_SECONDS


def next_sentence(wake):
    # A finished sentence for Bob, or None if there is none yet.
    # Until "Hey Bob" is heard, only the tiny listener works, and only the last 2 seconds are kept.
    global called
    with mic_lock:
        new = bytes(fresh)
        fresh.clear()
        if not called and time.time() >= awake_until:
            del around[:-RATE * 2 * 2]
    if not called and time.time() >= awake_until:
        if not wake_on or not wake.hears(new):
            return None
        called = True
        hearing.wake()  # it gets ready while you finish the sentence
    with mic_lock:
        sound = bytes(around)
    if len(sound) < RATE:
        return None
    end = ear.speech_end(sound)
    too_long = len(sound) > RATE * 2 * 14  # endless talking or game voices
    if end and (len(sound) - end >= END_QUIET or too_long):
        with mic_lock:
            del around[:len(sound)]
        called = False
        wake.forget()
        return sound[:end + PAUSE]
    if not end:
        with mic_lock:  # nobody is talking: keep only the last half second
            del around[:max(0, len(around) - RATE)]
        called = False
    return None


# After the tiny listener has heard his name, the ear may write it a little wrong: "He Bob", "Hey bop"
NAME = r"(?:bob|bobby|bobb|bop|bab|bub|barb)"
LOOSE = re.compile(rf"^.*?\b(?:hey|hay|hi|ok|okay)\W+{NAME}\b\W*|^\W*(?:(?:he|a|ah|eh)\W+)?{NAME}\b\W*", re.IGNORECASE)


# What the ear makes of the first word when it is said quickly after his name
SLIPS = {"openpen": "open", "openen": "open", "opened": "open", "closed": "close", "paused": "pause", "played": "play",
         "muted": "mute", "locked": "lock", "minimized": "minimise", "minimised": "minimise", "maximized": "maximise",
         "stopped": "stop", "showed": "show"}


def after_name(heard):
    # The command after his name, or None if his name was not in it
    wake = WAKE.match(heard) or LOOSE.match(heard)
    if not wake:
        return None
    first, _, rest = heard[wake.end():].strip().partition(" ")
    return f"{SLIPS.get(first.lower().strip(',.'), first)} {rest}".strip()


def decide(heard, second, awake=False):
    # (the command, the words to show), or (None, "") if it was not for him.
    # second: the same sentence as the Bangla ear wrote it, or a function that asks it. A clear English
    # command never goes there, so Bangla cannot get in the way of it.
    if jobs.QUIT.fullmatch(heard):  # "Quit Bob", also without his name in front
        return "goodbye", heard
    english = after_name(heard)
    if english is None and awake:
        english = heard
    if english and skills.known(jobs.clean(english)):
        return english, heard
    words = second() if callable(second) else second
    command, sure = bangla.understand(words) if words else (None, 0)
    if command and sure >= (0.8 if english else bangla.ENOUGH):
        return command, words
    return (None, "") if english is None else (english, heard)


def hear(sound):
    global thinking
    new_turn()
    thinking = True
    try:
        _hear(sound)
    finally:
        thinking = False


# "Bob, come up" is the same as only calling him
COME_UP = re.compile(r"\W*(?:come (?:up|here|out|over|on up)|show yourself|pop up)\W*", re.IGNORECASE)


def _hear(sound):
    # Acts only on sentences meant for BOB
    global awake_until, come_up
    started = time.time() - len(sound) / (RATE * 2) - 1
    command, heard = decide(understand(sound), hearing.in_bangla, started <= awake_until)
    if command is None or not heard:
        return  # noise, or not for BOB: nothing is printed or kept
    keep_recording(sound)
    print("Heard:", heard)
    if command.strip() and not COME_UP.fullmatch(command):
        handle(command)
    else:
        if jobs.quiet:
            beep(1200)  # so you still know he heard you
        hearing.wake()
        come_up = True
        speak(random.choice(jobs.YES))
        awake_until = time.time() + AWAKE_SECONDS


def key_listener():
    from pynput import keyboard
    import ctypes
    held = lambda key: ctypes.windll.user32.GetAsyncKeyState(key) & 0x8000

    def key_event(message, data):
        if data.vkCode == KEY_B and message in (0x100, 0x104) and jobs.on_quit and held(CTRL) and held(ALT):
            jobs.on_quit()
            listener.suppress_event()  # no program gets this B
        if data.vkCode == PRINT_SCREEN:
            if not print_screen_on:
                return  # Windows gets the key as usual
            if message in (0x101, 0x105):  # act when the key is let go
                toggle_mic()
            listener.suppress_event()  # stop Windows taking its own screenshot

    listener = keyboard.Listener(win32_event_filter=key_event)
    return listener


def microphones():
    # name -> device number, one entry per real microphone
    found = {}
    default_api = sd.query_hostapis(0)
    for number in default_api["devices"]:
        device = sd.query_devices(number)
        if device["max_input_channels"] > 0:
            found[device["name"]] = number
    return found


def open_mic():
    number = microphones().get(microphone) if microphone else None
    try:
        stream = sd.RawInputStream(samplerate=RATE, blocksize=1600, dtype="int16", channels=1,
                                   latency="low", device=number, callback=mic_callback)
    except Exception as error:
        print("That microphone did not open, using the default one:", error)
        stream = sd.RawInputStream(samplerate=RATE, blocksize=1600, dtype="int16", channels=1,
                                   latency="low", callback=mic_callback)
    stream.start()
    return stream


def listen():
    global state, called, thinking
    with_com()
    started = time.time()
    for name in ear.needed(hearing.big, hearing.bangla):
        ear.download(name)
    wake = ear.Wake()
    ear.speech_end(bytes(RATE))

    restart_mic.clear()
    for attempt in range(10):  # just after sign-in the sound system may not be ready
        try:
            stream = open_mic()
            break
        except Exception:
            if attempt == 9:
                raise
            time.sleep(3)
    key_listener().start()
    state = "idle"
    print(f"Ready after {time.time() - started:.1f} s")
    threading.Thread(target=skills.warm_up, daemon=True).start()
    if greeting_on and not whisper:
        speak(jobs.greeting(time.localtime().tm_hour))
    guess = None
    resting = time.time() + 20  # when to give back what only the start needed
    while True:
        if resting and time.time() > resting and not speaking.is_set():
            resting = 0
            ear.give_back()
        if hearing.tidy():
            resting = time.time() + 3
        try:
            sound = recordings.get(timeout=0.1 if called or mic_on else 0.2)  # Print Screen recordings
        except queue.Empty:
            try:
                if restart_mic.is_set():
                    restart_mic.clear()
                    stream.close()
                    stream = open_mic()
                if not mic_on:
                    for text in tasks.due():
                        beep(1200)
                        new_turn("Reminder")
                        put_up(text, 30)  # your words are only written, so they stay up longer
                        speak(text, True)
                if mic_on:
                    guess = listen_ahead(guess)
                else:
                    sentence = next_sentence(wake)
                    if sentence:
                        hear(sentence)
            except Exception as error:
                print("Listening failed:", error)
                called = thinking = False
                time.sleep(1)
            continue
        new_turn()
        thinking = True
        heard = finish(sound, guess)
        guess = None
        keep_recording(sound)
        print("Heard:", heard)
        new_turn(heard)
        # The guess may have been made before your last words, so the Bangla ear is given all of them
        handle(decide(heard, lambda: understand(sound) and hearing.in_bangla(), True)[0] or "")


def run_engine():
    global state, problem
    try:
        listen()
    except Exception as error:
        print("BOB stopped:", repr(error))
        problem = str(error)
        state = "off"


if __name__ == "__main__":
    import ui

    ui.main()
