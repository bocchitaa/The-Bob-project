# Your choices, saved in settings.json
import json
import os
from pathlib import Path

import paths
import secret

FILE = paths.DATA / "settings.json"
DEFAULTS = {
    "volume": 100, "wake": True, "print_screen": True, "greeting": True,
    "wait": 10, "microphone": "", "voice_id": "",
    "game": "", "fish_key": "", "button": True, "button_x": None, "button_y": None,
    "look": "auto", "big_ear": False, "rest": 30,
    "popup": True, "whisper": False,
    "bangla": True, "main_browser": "brave", "video": "full",
    "set_up": False,  # True once the first-start page is done
}


def load():
    values = dict(DEFAULTS)
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        for key, default in DEFAULTS.items():
            value = saved.get(key, default)
            if default is None or type(value) is type(default):
                values[key] = value
        values["set_up"] = saved.get("set_up", True)  # settings from an older Bob: no need to ask again
        locked = values["fish_key"]
        values["fish_key"] = secret.unlock(locked)
        if values["fish_key"] and values["fish_key"] == locked:
            save(values)  # an older Bob kept the key readable
    except (OSError, ValueError, AttributeError):
        pass  # no file yet, or a broken one: use the usual values
    if not values["fish_key"]:
        values["fish_key"] = shared_key()
    return values


def shared_key():
    # The key you already gave Long Voice, so you only paste it once
    try:
        file = Path(os.environ["LOCALAPPDATA"]) / "LongVoice" / "settings.json"
        return str(json.loads(file.read_text(encoding="utf-8")).get("key", ""))
    except (OSError, KeyError, ValueError, AttributeError):
        return ""


def save(values):
    # The file gets the encrypted key; the values in use keep the readable one
    written = dict(values, fish_key=secret.lock(values["fish_key"]))
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(written, indent=2), encoding="utf-8")
    temp.replace(FILE)
