# Where BOB keeps his files, both as a script and as BOB.exe
import os
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)  # True inside BOB.exe
CODE = Path(__file__).parent
ASSETS = Path(getattr(sys, "_MEIPASS", CODE)) / "assets"
# Bob's own folder. The setup puts the exe right into it, build.bat into dist\BOB inside it.
HOME = Path(sys.executable).parent if FROZEN else CODE
if FROZEN and [part.lower() for part in HOME.parts[-2:]] == ["dist", "bob"]:
    HOME = HOME.parents[1]
# Settings, speech models and saved voices. They stay when the exe is built again.
DATA = Path(os.environ.get("BOB_DATA") or HOME / "data")  # BOB_DATA is for tests
DATA.mkdir(parents=True, exist_ok=True)
WINDOWS = os.name == "nt"
