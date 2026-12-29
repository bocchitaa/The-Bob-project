# Bob's hearing, in three parts, so that he needs little memory:
#  1. Wake: a tiny listener inside Bob that only knows the words "Hey Bob". Always on.
#  2. speech_end: finds where you stop talking. Tiny too.
#  3. Ear: turns speech into words. This is the big one, so it is a second process. It starts
#     when Bob is called, and ends some time after the last command. Windows then gets all of its memory back.
import hashlib
import json
import os
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path
from urllib.request import urlretrieve

import paths

RATE = 16000
MODELS = paths.DATA / "models"
FROM = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
SMALL = "sherpa-onnx-nemo-parakeet_tdt_ctc_110m-en-36000-int8"
BIG = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
WAKE = "sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01"
VAD = "silero_vad.onnx"
BANGLA = "sherpa-onnx-streaming-zipformer-bn-vosk-2026-02-09"
# name -> (address, checksum)
FILES = {
    SMALL: (FROM + f"asr-models/{SMALL}.tar.bz2", "17f945007b52ccd8b7200ffc7c5652e9e8e961dfdf479cefcabd06cf5703630b"),
    BIG: (FROM + f"asr-models/{BIG}.tar.bz2", "32138e576b4f074155bb3c51f3a7c242c741948b5fce2c6e670cfbf43ccd4775"),
    WAKE: (FROM + f"kws-models/{WAKE}.tar.bz2", "f170013b4716e41b62b9bfd809687c207cef798ef9bc6534d524e17af9b6561a"),
    BANGLA: (FROM + f"asr-models/{BANGLA}.tar.bz2", "1bc89d81ee33ba7ddef8454736aeeb55e3cc1593274272485c6da342202b4b18"),
    VAD: (FROM + f"asr-models/{VAD}", "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6"),
}
progress = ""                # what is being downloaded, for the window


def there(name):
    return (MODELS / name).is_file() if name == VAD else (MODELS / name / "tokens.txt").is_file()


def needed(big=False, bangla=False):
    return [VAD, WAKE, BIG if big else SMALL, *([BANGLA] if bangla else [])]


def ready(big=False, bangla=False):
    return all(there(name) for name in needed(big, bangla))


def download(name):
    # Once. Checked before it is used, and only a whole model is ever put in place.
    global progress
    if there(name):
        return
    MODELS.mkdir(exist_ok=True)
    address, checksum = FILES[name]
    file = MODELS / (name + ".part")
    print("Downloading", name)

    def told(blocks, size, total):
        global progress
        if total > 0:
            progress = f"{min(100, blocks * size * 100 // total)}% of {max(1, round(total / 1e6))} MB"
    try:
        urlretrieve(address, file, told)
        with open(file, "rb") as data:
            if hashlib.file_digest(data, "sha256").hexdigest() != checksum:
                raise RuntimeError("The download is damaged. Start Bob again.")
        if name == VAD:
            file.replace(MODELS / name)
            return
        progress = "unpacking"
        new = MODELS / "new"
        shutil.rmtree(new, ignore_errors=True)
        shutil.rmtree(MODELS / name, ignore_errors=True)
        with tarfile.open(file) as bundle:
            bundle.extractall(new, filter="data")
        (new / name).replace(MODELS / name)
        shutil.rmtree(new, ignore_errors=True)
    finally:
        progress = ""
        file.unlink(missing_ok=True)


# ---- 1. "Hey Bob" ----

class Wake:
    # The words, in the pieces this model knows. A low mark on purpose: it may be wrong now and then,
    # because the ear checks every sentence again before Bob does anything.
    WORDS = ("\u2581HE Y \u2581BO B :1.5 #0.1 @HEY_BOB\n\u2581OKAY \u2581BO B :1.5 #0.1 @OKAY_BOB\n"
             "\u2581HI \u2581BO B :1.5 #0.1 @HI_BOB\n\u2581BO B :1.5 #0.02 @BOB\n"
             # How his name sounds in the middle of Bangla
             "\u2581BA B :1.5 #0.03 @BOB_2\n\u2581BO P :1.5 #0.03 @BOB_3\n\u2581P O P :1.5 #0.03 @BOB_4\n"
             "\u2581P O B :1.5 #0.03 @BOB_5\n\u2581BO :1.5 #0.03 @BOB_6\n")

    def __init__(self):
        import sherpa_onnx
        folder = MODELS / WAKE
        words = folder / "bob.txt"
        words.write_text(self.WORDS, encoding="utf-8")
        part = lambda name: str(folder / f"{name}-epoch-12-avg-2-chunk-16-left-64.int8.onnx")
        self.model = sherpa_onnx.KeywordSpotter(
            tokens=str(folder / "tokens.txt"), encoder=part("encoder"), decoder=part("decoder"),
            joiner=part("joiner"), keywords_file=str(words), num_threads=1, provider="cpu")
        self.stream = self.model.create_stream()
        self.loud_until = 0.0

    def hears(self, sound, now=None):
        # True once the words were in what it was given up to now. sound: 16-bit samples
        import numpy as np
        now = time.time() if now is None else now
        samples = np.frombuffer(sound, dtype=np.int16)
        if not samples.size:
            return False
        if int(np.abs(samples.astype(np.int32)).max()) > 160:
            self.loud_until = now + 1.5
        elif now > self.loud_until:
            return False  # a silent room costs no work at all
        self.stream.accept_waveform(RATE, samples.astype(np.float32) / 32768)
        found = False
        while self.model.is_ready(self.stream):
            self.model.decode_stream(self.stream)
            if self.model.get_result(self.stream):
                found = True
                self.model.reset_stream(self.stream)
        return found

    def forget(self):
        self.stream = self.model.create_stream()


# ---- 2. where speech ends ----

_vad, _vad_lock = {}, threading.Lock()


def speech_end(sound, threshold=0.5):
    # Where the last spoken word stops (in bytes), or 0 if nobody spoke
    import numpy as np
    import sherpa_onnx
    with _vad_lock:
        if threshold not in _vad:
            config = sherpa_onnx.VadModelConfig()
            config.silero_vad.model = str(MODELS / VAD)
            config.silero_vad.threshold = threshold
            config.silero_vad.min_silence_duration = 0.1
            config.silero_vad.min_speech_duration = 0.1
            config.silero_vad.max_speech_duration = 60
            config.sample_rate = RATE
            config.num_threads = 1
            _vad[threshold] = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=70)
        vad = _vad[threshold]
        vad.reset()
        audio = np.frombuffer(sound, dtype=np.int16).astype(np.float32) / 32768
        for at in range(0, audio.size - 511, 512):
            vad.accept_waveform(audio[at:at + 512])
        vad.flush()
        end = 0
        while not vad.empty():
            end = max(end, vad.front.start + len(vad.front.samples))
            vad.pop()
    return min(end * 2, len(sound))


# ---- 3. the ear ----

def load(big):
    import sherpa_onnx
    threads = max(1, min(4, (os.cpu_count() or 2) // 2))
    folder = MODELS / (BIG if big else SMALL)
    tokens = str(folder / "tokens.txt")
    if big:
        return sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(folder / "encoder.int8.onnx"), decoder=str(folder / "decoder.int8.onnx"),
            joiner=str(folder / "joiner.int8.onnx"), tokens=tokens,
            model_type="nemo_transducer", num_threads=threads)
    return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
        model=str(folder / "model.int8.onnx"), tokens=tokens, num_threads=threads)


def load_bangla():
    # The second ear. It is told which words to expect, which helps it a lot with short commands.
    import sherpa_onnx
    import bangla
    folder = MODELS / BANGLA
    hints = folder / "bob.txt"
    hints.write_text("\n".join(bangla.hints()) + "\n", encoding="utf-8")
    # One line of the model's own list has no word in it, and the library stops at that
    words = folder / "bob.vocab"
    lines = (folder / "unigram_500.vocab").read_text(encoding="utf-8").split("\n")
    words.write_text("\n".join(line for line in lines if len(line.split()) == 2) + "\n", encoding="utf-8")
    return sherpa_onnx.OnlineRecognizer.from_transducer(
        tokens=str(folder / "tokens.txt"), encoder=str(folder / "encoder.onnx"), decoder=str(folder / "decoder.onnx"),
        joiner=str(folder / "joiner.onnx"), num_threads=max(1, min(4, (os.cpu_count() or 2) // 2)),
        decoding_method="modified_beam_search", max_active_paths=8, hotwords_file=str(hints), hotwords_score=1.5,
        modeling_unit="bpe", bpe_vocab=str(words))


def hear_bangla(model, sound):
    import numpy as np
    stream = model.create_stream()
    quiet = np.zeros(RATE // 2, dtype=np.float32)
    stream.accept_waveform(RATE, np.concatenate([quiet, sound, quiet]))
    stream.input_finished()
    while model.is_ready(stream):
        model.decode_stream(stream)
    return model.get_result(stream).strip()


def exactly(door, size):
    data = bytearray()
    while len(data) < size:
        piece = door.recv(min(65536, size - len(data)))
        if not piece:
            raise EOFError
        data += piece
    return bytes(data)


def send(door, data):
    door.sendall(struct.pack("<I", len(data)) + data)


def receive(door):
    return exactly(door, struct.unpack("<I", exactly(door, 4))[0])


AGAIN = b"bangla"            # asks for the same sentence once more, by the Bangla ear
DOOR = "BOB_EAR"             # how the ear learns where Bob waits for it


def serve():
    # The second process: BOB.exe --ear
    port, word, big, bangla = os.environ[DOOR].split(":")
    with socket.create_connection(("127.0.0.1", int(port)), 5) as door:
        door.settimeout(None)
        door.sendall(word.encode())
        import numpy as np
        try:
            model = load(big == "1")
            stream = model.create_stream()  # the first time is the slowest: do that before you speak
            stream.accept_waveform(RATE, np.zeros(RATE // 2, dtype=np.float32))
            model.decode_stream(stream)
        except Exception as error:
            send(door, json.dumps({"error": repr(error)}).encode())
            return
        send(door, b"{}")
        second = {}

        def get_second():
            try:
                second["model"] = load_bangla()
            except Exception as error:
                second["error"] = repr(error)
        # The Bangla ear is loaded after the English one has answered the door, so English commands never wait for it
        loading = threading.Thread(target=get_second, daemon=True)
        if bangla == "1":
            loading.start()
        last = b""
        while True:
            try:
                sound = receive(door)
            except (EOFError, OSError):
                return  # Bob let go: end, and give everything back
            try:
                if sound == AGAIN:
                    answer = {"text": ""}
                    if bangla == "1" and len(last) < RATE * 4 * 8:  # the commands are short
                        loading.join()
                        if "error" in second:
                            raise RuntimeError(second["error"])
                        answer["text"] = hear_bangla(second["model"], np.frombuffer(last, dtype=np.float32))
                else:
                    last = sound
                    stream = model.create_stream()
                    stream.accept_waveform(RATE, np.frombuffer(sound, dtype=np.float32))
                    model.decode_stream(stream)
                    answer = {"text": stream.result.text.strip()}
            except Exception as error:
                answer = {"error": repr(error)}
            send(door, json.dumps(answer).encode())


def command():
    if paths.FROZEN:
        return [sys.executable, "--ear"]
    return [sys.executable, str(paths.CODE / "start_bob.pyw"), "--ear"]


class Ear:
    def __init__(self):
        self.big = False
        self.bangla = False
        self.rest = 30           # seconds without work until it ends
        self.lock = threading.RLock()
        self.door = self.process = None
        self.used = 0.0

    def running(self):
        return self.process is not None and self.process.poll() is None

    def wake(self):
        # Starts it in the background, while you are still speaking
        self.used = time.time()
        if not self.running():
            threading.Thread(target=self._quietly, daemon=True).start()

    def _quietly(self):
        try:
            with self.lock:
                self._start()
        except Exception as error:
            print("The ear did not start:", error)

    def _start(self):
        if self.running() and self.door:
            return
        self._end()
        word = secrets.token_hex(16)
        with socket.socket() as wall:
            wall.bind(("127.0.0.1", 0))
            wall.listen(1)
            wall.settimeout(0.25)
            about = dict(os.environ, **{DOOR: f"{wall.getsockname()[1]}:{word}:{int(self.big)}:{int(self.bangla)}"})
            self.process = subprocess.Popen(command(), env=about, stdin=subprocess.DEVNULL,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            until = time.time() + 30
            while True:
                try:
                    door, _ = wall.accept()
                except TimeoutError:
                    if self.process.poll() is not None or time.time() > until:
                        self._end()
                        raise RuntimeError("his hearing did not start") from None
                    continue
                door.settimeout(60)
                try:
                    if secrets.compare_digest(exactly(door, 32), word.encode()):
                        break  # only our own process knows the word
                except (EOFError, OSError):
                    pass
                door.close()
        self.door = door
        self._answer()
        self.used = time.time()

    def _answer(self):
        answer = json.loads(receive(self.door))
        if "error" in answer:
            raise RuntimeError(answer["error"])
        return answer

    def transcribe(self, audio):
        with self.lock:
            for attempt in (1, 2):
                try:
                    self._start()
                    send(self.door, audio.astype("float32").tobytes())
                    text = self._answer()["text"]
                    self.used = time.time()
                    return text
                except Exception as error:
                    self._end()
                    if attempt == 2:
                        raise
                    print("Trying the ear once more:", repr(error))

    def in_bangla(self):
        # The sentence it has just heard, as the Bangla ear writes it. "" without that ear.
        if not self.bangla:
            return ""
        with self.lock:
            try:
                send(self.door, AGAIN)
                text = self._answer()["text"]
                self.used = time.time()
                return text
            except Exception as error:
                print("The Bangla ear did not work:", repr(error))
                self._end()
                return ""

    def tidy(self):
        # Called now and then: ends it when it has had nothing to do. True if it did.
        if self.process is None or time.time() - self.used < self.rest or not self.lock.acquire(blocking=False):
            return False
        try:
            self._end()
            return True
        finally:
            self.lock.release()

    def _end(self):
        if self.door:
            self.door.close()  # it ends by itself when Bob lets go
            self.door = None
        if self.process:
            try:
                self.process.wait(2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(2)
            self.process = None

    def stop(self):
        with self.lock:
            self._end()


def give_back():
    # What was only needed while starting goes back to Windows. It takes back what it needs later.
    import gc
    gc.collect()
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.SetProcessWorkingSetSize.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
        kernel.SetProcessWorkingSetSize(kernel.GetCurrentProcess(), ctypes.c_size_t(-1).value, ctypes.c_size_t(-1).value)
