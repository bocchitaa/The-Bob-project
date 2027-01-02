# Double-click this to run BOB hidden. build.bat turns it into BOB.exe.
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # else numpy sets memory aside for every core

import paths

if "--ear" in sys.argv:  # the part that turns speech into words, started by Bob when he needs it
    import ear

    ear.serve()
    sys.exit(0)

if sys.stdout is None or paths.FROZEN or str(sys.executable).lower().endswith("pythonw.exe"):
    log = open(paths.DATA / "bob.log", "w", buffering=1, encoding="utf-8")
    sys.stdout = sys.stderr = log


def selftest():
    # build.bat runs this to check that the exe has everything inside. It also fetches what he needs to hear.
    import customtkinter, comtypes.client, numpy, PIL.ImageGrab, psutil  # noqa
    import pycaw.pycaw, pynput.keyboard, pyperclip, pystray, sounddevice  # noqa
    import bob
    import ear
    import skills
    import miniaudio, phone, ui, words  # noqa
    assert phone.picture("BOB:TEST/192.168.0.10").width > 200

    for name in ("bob_full.png", "bob_icon.png", "bob.ico"):
        assert (paths.ASSETS / name).exists(), name
    assert len(skills.SKILLS) > 100
    if paths.FROZEN:
        bob.make_voice_folders()
    lines = [line for line in bob.jobs.ALL_REPLIES if bob._voice_path(line).exists()]
    assert all(bob._load_voice(line) for line in lines)
    print("Voice lines ready:", len(lines))
    for name in ear.needed(bangla=True):
        ear.download(name)
    ear.Wake().hears(bytes(32000))
    ear.speech_end(bytes(32000))
    bob.hearing.bangla = True
    heard = bob.hearing.transcribe(numpy.zeros(16000, dtype="float32"))  # starts the second process, as in real use
    bob.hearing.stop()
    print("The ear answers:", repr(heard))
    if paths.FROZEN:
        ui.leave_address()  # from now on Smooth starts this copy
    print("Self test passed.")


if "--selftest" in sys.argv:
    try:
        selftest()
    except BaseException as error:
        print("Self test failed:", repr(error))
        sys.exit(1)
    sys.exit(0)

if "--remove" in sys.argv:  # "Uninstall Bob.bat" has asked already, and closed him
    import remove

    remove.start()
    sys.exit(0)

import ui

ui.main(quiet="--quiet" in sys.argv, for_phone="--phone" in sys.argv)
