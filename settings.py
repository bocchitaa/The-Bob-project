# Your choices, saved in settings.json
import json
from pathlib import Path

import paths

FILE = paths.DATA / "settings.json"
DEFAULTS = {
    "volume": 100, "wake": True, "print_screen": True, "greeting": True,
    "wait": 10, "microphone": "",
    "game": "", "button": True, "button_x": None, "button_y": None,
    "look": "auto", "big_ear": False, "rest": 30,
    "popup": True, "whisper": False,
    "bangla": True, "main_browser": "windows", "video": "full", "city": "",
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
    except (OSError, ValueError, AttributeError):
        pass  # no file yet, or a broken one: use the usual values
    return values


def save(values):
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(values, indent=2), encoding="utf-8")
    temp.replace(FILE)
