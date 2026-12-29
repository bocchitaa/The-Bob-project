# Keeps the Fish Audio key encrypted. Windows locks it to your Windows account, so a copied settings.json is no use to others.
import base64
import ctypes
from ctypes import wintypes

MARK = "encrypted:"


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def _windows(work, data):
    # work is CryptProtectData or CryptUnprotectData
    given = Blob(len(data), ctypes.create_string_buffer(data, len(data)))
    answer = Blob()
    no_questions = 1
    if not work(ctypes.byref(given), None, None, None, None, no_questions, ctypes.byref(answer)):
        raise OSError("Windows could not encrypt or decrypt the key")
    try:
        return ctypes.string_at(answer.data, answer.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(answer.data)


def lock(text):
    if not text:
        return ""
    return MARK + base64.b64encode(_windows(ctypes.windll.crypt32.CryptProtectData, text.encode("utf-8"))).decode("ascii")


def unlock(text):
    # "" if it was locked on another PC or by another account
    if not text.startswith(MARK):
        return text  # from an older version, not encrypted yet
    try:
        return _windows(ctypes.windll.crypt32.CryptUnprotectData, base64.b64decode(text[len(MARK):])).decode("utf-8")
    except (OSError, ValueError):
        return ""
