# Bob's memory: the to-do list, timers and reminders. Kept in tasks.json, so a restart loses nothing.
import json
import re
import threading
import time

import paths

FILE = paths.DATA / "tasks.json"
lock = threading.RLock()
todo = []        # texts
reminders = []   # {"at": seconds since 1970, "text": what to say, "timer": True or False}

EMPTY = "Your list is empty, sir."
ADDED = "It's on your list."
CROSSED = "Crossed off."
CLEARED = "Your list is clean, sir."
NOT_THERE = "That one is not on your list, sir."
TIMER_ON = "The timer is running."
WILL_REMIND = "I will remind you, sir."
NO_REMINDERS = "Nothing is waiting, sir."
CANCELLED = "Cancelled."
TIME_UP = "Your time is up, sir."
REMINDER = "Sir, a reminder."
NO_TIME = "I didn't catch the time, sir."
FIXED = (EMPTY, ADDED, CROSSED, CLEARED, NOT_THERE, TIMER_ON, WILL_REMIND, NO_REMINDERS,
         CANCELLED, TIME_UP, NO_TIME)

UNITS = {"second": 1, "minute": 60, "hour": 3600}
AMOUNT = r"([a-z0-9. -]+?) (second|minute|hour)s?"


def load():
    with lock:
        try:
            saved = json.loads(FILE.read_text(encoding="utf-8"))
            todo[:] = [t for t in saved["todo"] if isinstance(t, str)]
            reminders[:] = [r for r in saved["reminders"]
                            if isinstance(r["at"], (int, float)) and isinstance(r["text"], str)]
        except (OSError, ValueError, KeyError, TypeError):
            pass


def save():
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps({"todo": todo, "reminders": reminders}, indent=2), encoding="utf-8")
    temp.replace(FILE)


def seconds(text):
    # "5 minutes", "half an hour", "one hour and 20 minutes" -> seconds, or None
    import jobs
    text = re.sub(r"\bhalf an hour\b", "30 minutes", text)
    text = re.sub(r"\ban? hour and a half\b", "90 minutes", text)
    text = re.sub(r"\b(an?) (second|minute|hour)", r"1 \2", text)
    total = 0
    rest = text
    for amount, unit in re.findall(AMOUNT, text):
        number = jobs.to_number(re.sub(r"^and ", "", amount.strip()))
        if number is None:
            return None
        total += number * UNITS[unit]
        rest = rest.replace(amount, "", 1)
    left = re.sub(r"\b(seconds?|minutes?|hours?|and)\b", "", rest).strip()
    return total if total > 0 and not left else None


def clock(text, now):
    # "5 30 pm", "17 45", "8 am" -> the next moment with that time, or None
    found = re.fullmatch(r"(\d{1,2})(?: (\d{2}))?(?: ?(am|pm|a m|p m))?(?: o'?clock)?", text.strip())
    if not found:
        return None
    hour, minute = int(found[1]), int(found[2] or 0)
    half = (found[3] or "").replace(" ", "")
    if minute > 59 or hour > 23 or (half and not 1 <= hour <= 12):
        return None
    if half:
        hour = hour % 12 + (12 if half == "pm" else 0)
    day = time.localtime(now)
    options = [hour] if half or hour > 12 else [hour, hour + 12]  # "at 5" means the next 5
    for ahead in (0, 1):
        for h in options:
            at = time.mktime((day.tm_year, day.tm_mon, day.tm_mday + ahead, h % 24, minute, 0, 0, 0, -1))
            if at > now:
                return at
    return None


def add_reminder(at, text, timer=False):
    with lock:
        reminders.append({"at": at, "text": text, "timer": timer})
        reminders.sort(key=lambda r: r["at"])
        save()


def due(now=None):
    # The reminders whose time has come, taken off the list
    now = time.time() if now is None else now
    with lock:
        ready = [r for r in reminders if r["at"] <= now]
        if ready:
            reminders[:] = [r for r in reminders if r["at"] > now]
            save()
    return [TIME_UP if r.get("timer") else f"{REMINDER[:-1]}: {r['text']}." for r in ready]


def in_words(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def run(command, now=None):
    # What Bob says, or None if this is not about lists or time
    now = time.time() if now is None else now
    lists = r"(?:my |the )?(?:to ?do |to-do |shopping |task )?list"
    found = re.fullmatch(rf"(?:add|put|write) (.+?) (?:to|on|in) {lists}", command)
    if found:
        with lock:
            todo.append(found[1])
            save()
        return ADDED
    if re.fullmatch(rf"(?:what(?:'s| is)(?: there)? on|read(?: me)?|show(?: me)?|tell me) {lists}|"
                    r"what do i have to do(?: today)?", command):
        with lock:
            return f"You have {len(todo)}: {in_words(todo)}." if todo else EMPTY
    if re.fullmatch(rf"(?:clear|empty|delete|wipe) {lists}", command):
        with lock:
            todo.clear()
            save()
        return CLEARED
    found = (re.fullmatch(rf"(?:remove|delete|cross off|cross|take|tick off) (.+?) (?:from|off|on) {lists}", command)
             or re.fullmatch(r"(?:cross off|tick off|i finished|i'm done with) (.+)", command))
    if found:
        name = re.sub(r"^the ", "", found[1])
        with lock:
            for item in todo:
                if item == name or name in item:
                    todo.remove(item)
                    save()
                    return CROSSED
        return NOT_THERE

    found = (re.fullmatch(r"(?:set|start|make)(?: me)?(?: a| the)? timer (?:for|of) (.+)", command)
             or re.fullmatch(r"(?:set|start|make)(?: me)?(?: a| an)? (.+) timer", command)
             or re.fullmatch(r"timer (?:for )?(.+)", command))
    if found:
        wait = seconds(found[1])
        if wait is None:
            return NO_TIME
        add_reminder(now + wait, "", True)
        return TIMER_ON
    if command.startswith("remind me"):
        rest = command.removeprefix("remind me").strip()
        for pattern in (r"in (?P<wait>.+?(?:second|minute|hour)s?(?: and a half)?) (?:to|that|about) (?P<text>.+)",
                        r"at (?P<clock>[\d ]+(?:am|pm|a m|p m)?(?: o'?clock)?) (?:to|that|about) (?P<text>.+)",
                        r"(?:to|that|about) (?P<text>.+) in (?P<wait>.+?(?:second|minute|hour)s?(?: and a half)?)",
                        r"(?:to|that|about) (?P<text>.+) at (?P<clock>[\d ]+(?:am|pm|a m|p m)?(?: o'?clock)?)"):
            found = re.fullmatch(pattern, rest)
            if found:
                parts = found.groupdict()
                wait = seconds(parts["wait"]) if parts.get("wait") else None
                at = now + wait if wait else clock(parts["clock"], now) if parts.get("clock") else None
                if at:
                    add_reminder(at, parts["text"])
                    return WILL_REMIND
        return NO_TIME
    if re.fullmatch(r"(?:cancel|stop|delete|clear|remove)(?: the| my| all| all my| all the)* (?:timers?|reminders?)", command):
        timers = "timer" in command
        with lock:
            keep = [r for r in reminders if bool(r.get("timer")) != timers]
            none = len(keep) == len(reminders)
            reminders[:] = keep
            save()
        return NO_REMINDERS if none else CANCELLED
    if re.fullmatch(r"(?:what are|read|show|tell me)(?: me)?(?: my| the)? (?:reminders|timers)|"
                    r"how long is left|how much time is left", command):
        with lock:
            if not reminders:
                return NO_REMINDERS
            first = reminders[0]
        left = max(1, round((first["at"] - now) / 60))
        what = "the timer" if first.get("timer") else first["text"]
        return f"{len(reminders)} waiting. Next is {what}, in {left} minute{'s' if left != 1 else ''}."
    return None


load()
