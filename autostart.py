# "Start with Windows": one entry in your own user's startup list
import sys
from pathlib import Path

import paths

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "BOB"


def command():
    if paths.FROZEN:
        return f'"{sys.executable}"'
    hidden = Path(sys.executable).with_name("pythonw.exe")  # no black window
    return f'"{hidden}" "{paths.CODE / "start_bob.pyw"}"'


def current():
    # What the startup list runs for BOB, or "" if he is not on it
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0]
    except (ImportError, OSError):
        return ""


def set_on(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
        if on:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command() + " --quiet")
            no_waiting(winreg)
        else:
            try:
                winreg.DeleteValue(key, NAME)
            except FileNotFoundError:
                pass  # already off


def follow():
    # BOB.exe has moved since "Start with Windows" was switched on: start this one instead
    if paths.FROZEN and current() not in ("", command() + " --quiet"):
        try:
            set_on(True)
        except OSError as error:
            print("Could not update the startup entry:", error)


def no_waiting(winreg):
    # Windows waits some seconds after sign-in before it starts anything. This ends that wait,
    # for every program that starts with Windows under your account.
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                          r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize") as key:
        for name in ("StartupDelayInMSec", "WaitForIdleState"):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 0)


def remove_if_ours(programs):
    # For "Remove Bob": leaves another copy of BOB's entry alone
    value = current().lower()
    if value and any(f'"{program}"'.lower() in value for program in programs):
        set_on(False)
