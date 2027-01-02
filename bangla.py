# The commands in Bangla. The Bangla ear writes words a little wrong ("কাটু" for "কাটো"), so a sentence is compared
# with every way of saying each command, and the closest one counts, if it is close enough.
import re
from collections import namedtuple
from difflib import SequenceMatcher

Command = namedtuple("Command", "say about does ways")

DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# How the volumes are said, also the usual spoken ways
NUMBERS = {
    0: ("শূন্য", "জিরো"), 10: ("দশ", "টেন"), 20: ("বিশ", "কুড়ি", "টুয়েন্টি"), 25: ("পঁচিশ",), 30: ("ত্রিশ", "তিরিশ", "থার্টি"),
    40: ("চল্লিশ", "ফর্টি"), 50: ("পঞ্চাশ", "ফিফটি"), 60: ("ষাট", "সিক্সটি"), 70: ("সত্তর", "সেভেন্টি"), 75: ("পঁচাত্তর",),
    80: ("আশি", "এইটি"), 90: ("নব্বই", "নাইন্টি"), 100: ("একশো", "একশ", "ফুল", "হান্ড্রেড")}

# (what to say, what it does, the English command it stands for, or a word that jobs.py knows, other ways to say it)
COMMANDS = [Command("Bob" + row[0].removeprefix("বব"), *row[1:]) for row in (
    ("বব পিসি অফ করো", "Shuts the PC down in one minute", "shut down the pc", ("পিসি বন্ধ করো", "কম্পিউটার বন্ধ করো", "কম্পিউটার অফ করো")),
    ("বব পিসি অফ ক্যান্সেল", "Stops that", "cancel shutdown", ("পিসি অফ ক্যানসেল", "পিসি বন্ধ ক্যান্সেল", "শাটডাউন ক্যান্সেল")),
    ("বব পিসি রিস্টার্ট", "Restarts in one minute", "restart the pc", ("রিস্টার্ট দাও", "পিসি রিস্টার্ট করো")),
    ("বব পিসি লক", "Locks the PC", "lock the pc", ("লক করো", "পিসি লক করো")),
    ("বব সাউন্ড বাড়াও", "Louder", "volume up", ("সাউন্ড বাড়িয়ে দাও", "ভলিউম বাড়াও")),
    ("বব সাউন্ড কমাও", "Quieter", "volume down", ("সাউন্ড কমিয়ে দাও", "ভলিউম কমাও")),
    ("বব সাউন্ড বন্ধ", "Mutes the PC", "mute the sound", ("সাউন্ড অফ", "সাউন্ড মিউট", "মিউট করো")),
    ("বব সাউন্ড নাই", "Brings the sound back, also of the browser", "sound back", ("সাউন্ড অন", "সাউন্ড দাও", "আনমিউট করো")),
    ("বব ইউটিউব", "YouTube, full screen", "bangla youtube", ("ইউটিউব খোলো", "ইউটিউব চালাও", "ইউটিউব ওপেন করো")),
    ("বব ইউটিউব কাটো", "Closes YouTube", "bangla close browser", ("ইউটিউব বন্ধ করো", "ব্রাউজার কাটো", "ব্রাউজার বন্ধ করো")),
    ("বব যমুনা টিভি", "Jamuna TV on YouTube", "news jamuna tv", ("যমুনা টিভি চালাও", "যমুনা নিউজ")),
    ("বব সময় টিভি", "Somoy TV on YouTube", "news somoy tv", ("সময় টিভি চালাও", "সময় নিউজ")),
    ("বব একাত্তর টিভি", "Ekattor TV on YouTube", "news ekattor tv", ("একাত্তর টিভি চালাও",)),
    ("বব ইন্ডিপেন্ডেন্ট টিভি", "Independent TV on YouTube", "news independent television bangladesh", ("ইন্ডিপেন্ডেন্ট টিভি চালাও",)),
    ("বব চ্যানেল টোয়েন্টিফোর", "Channel 24 on YouTube", "news channel 24 bangladesh", ("চ্যানেল চব্বিশ", "চ্যানেল টুয়েন্টি ফোর")),
    ("বব এটা কাটো", "Closes the tab", "close this tab", ("এইটা কাটো", "এটা বন্ধ করো", "ট্যাব কাটো")),
    ("বব পাই না কিছু", "Loads the page again", "refresh the page", ("কিছু পাই না", "রিফ্রেশ করো", "রিফ্রেশ দাও")),
    ("বব কয়টা বাজে", "He tells you the time", "what time is it", ("কটা বাজে", "কইটা বাজে", "কষ্টা বাজে", "সময় কত", "এখন কয়টা বাজে")),
    ("বব নামাজ কয়টায়", "Today's prayer times, for your city", "prayer times", ("নামাজ কইটায়", "নামাজ কর্তা", "নামাজের সময়", "নামাজ কখন", "আজান কয়টায়")),
    ("বব গান থামাও", "Pause", "pause the music", ("গান বন্ধ করো", "ভিডিও থামাও")),
    ("বব স্ক্রিনশট নাও", "Saved in Pictures, BOB", "take a screenshot", ("স্ক্রিনশট", "স্ক্রিনশট দাও")),
    ("বব ডেস্কটপ দেখাও", "Minimises everything", "show the desktop", ("ডেস্কটপ",)),
    ("বব চুপ", "He is quiet at once", "shut up", ("চুপ করো", "চুপ থাকো")),
    ("বব কথা বলো", "He talks again", "talk again", ("আবার কথা বলো",)),
    ("বব গান চালাও", "Bangla songs on YouTube", "bangla songs", ("গান ছাড়ো", "একটা গান চালাও")),
    ("বব আবার চালাও", "Goes on after a pause", "resume the music", ("গান আবার চালাও", "ভিডিও চালাও")),
    ("বব ফেসবুক খোলো", "Facebook", "bangla site facebook", ("ফেসবুক", "ফেসবুক চালাও")),
    ("বব গুগল খোলো", "Google", "bangla site google", ("গুগল", "গুগল ওপেন করো")),
    ("বব ডাউনলোড খোলো", "Your downloads folder", "open downloads", ("ডাউনলোড ফোল্ডার খোলো", "ডাউনলোড দেখাও")),
    ("বব ক্যালকুলেটর খোলো", "The calculator", "open the calculator", ("ক্যালকুলেটর", "ক্যালকুলেটর ওপেন করো")),
    ("বব আজকে আবহাওয়া কেমন", "The weather", "how's the weather", ("আবহাওয়া কেমন", "আবহাওয়া দেখাও")),
    ("বব আজকে কত তারিখ", "Today's date", "what's the date", ("আজ কত তারিখ", "তারিখ বলো")),
    ("বব চার্জ কত আছে", "The battery", "how much battery is left", ("ব্যাটারি কত আছে", "চার্জ কত")),
    ("বব এটা ছোট করো", "Minimises the window", "minimise this", ("উইন্ডো ছোট করো",)),
    ("বব এটা বড় করো", "Maximises the window", "maximise this", ("উইন্ডো বড় করো",)),
    ("বব গুড নাইট", "Bob closes", "good night", ("শুভ রাত্রি", "বব বন্ধ হও")),
)]
SOUND_WORDS = ("সাউন্ড", "ভলিউম")
SOUND_LINE = Command("Bob সাউন্ড ৮০", "Any volume in tens, 0 to 100, also 25 and 75", None, ())
NAME = re.compile(r"^(?:হেই |হে |এই |ও )?(?:[Bb]ob|বাপ|পাপ|বব্ব|বক্স|বদ|ববু|বব|বক|বপ|বাব|বহু|খুব|বও|পব|পপ|পোব|বোব)\s*")


def one_way(text):
    # One spelling for letters that can be written in two ways
    for old, new in (("\u09a1\u09bc", "\u09dc"), ("\u09a2\u09bc", "\u09dd"), ("\u09af\u09bc", "\u09df"), ("\u200c", ""), ("\u200d", "")):
        text = text.replace(old, new)
    return text


def plain(text):
    # No marks, no spaces
    text = one_way(text.translate(DIGITS))
    return re.sub(r"[^\u0980-\u09ff0-9]+", "", text)


# Polite talk means the same as the short way: "একটু সাউন্ড বাড়িয়ে দিন" is "সাউন্ড বাড়াও"
EXTRA = {"একটু", "ভাই", "ভাইয়া", "আমাকে", "আমার", "তো", "জরা"}
SHORT = (
    (r"(দিন|দেন|দিবেন|দেবেন|দিবা|দিও|দিয়েন|দে)", "দাও"), (r"দাও না", "দাও"),
    (r"(করেন|করুন|করবেন|করবা|কইরো|কর|করে দাও|করে দাও তো)", "করো"),
    (r"(খুলুন|খোলেন|খুলবেন|খোল|খুলো|খুলে দাও)", "খোলো"), (r"(চালান|চালাবেন|চালিয়ে দাও|ছেড়ে দাও|ছাড়েন)", "চালাও"),
    (r"(বাড়ান|বাড়াবেন|বাড়িয়ে দাও|বাড়াই দাও)", "বাড়াও"), (r"(কমান|কমাবেন|কমিয়ে দাও|কমাই দাও)", "কমাও"),
    (r"(থামান|থামাবেন|থামিয়ে দাও)", "থামাও"), (r"(কাটেন|কাটুন|কাটবেন|কেটে দাও)", "কাটো"),
    (r"(নেন|নিন|নিবেন|নিয়ে নাও)", "নাও"), (r"(দেখান|দেখাবেন|দেখিয়ে দাও)", "দেখাও"),
    (r"(বলেন|বলুন|বলবেন|বলে দাও)", "বলো"), (r"(থাকেন|থাকুন)", "থাকো"))


def short(text):
    # The plain way of saying it
    text = " ".join(one_way(text).split())
    for polite, simple in SHORT:
        text = re.sub(rf"(?<!\S){one_way(polite)}(?!\S)", one_way(simple), text)
    return " ".join(word for word in text.split() if word not in {one_way(w) for w in EXTRA})


# Sounds that the ear mixes up count as the same
SAME = str.maketrans({"ী": "ি", "ূ": "ু", "ো": "ু", "ঁ": "", "শ": "স", "ষ": "স", "ণ": "ন", "য": "জ", "ঃ": "", "্": ""})


def sound_of(text):
    return plain(text).translate(SAME)


def alike(heard, wanted):
    # 0 to 1. The ear often adds a syllable at the end, so a little more there costs less than a wrong word.
    best = SequenceMatcher(None, heard, wanted, autojunk=False).ratio()
    if len(heard) > len(wanted) >= 4:
        cut = heard[:len(wanted) + 1]
        best = max(best, SequenceMatcher(None, cut, wanted, autojunk=False).ratio() - 0.04)
    return best


def _all_ways():
    for command in COMMANDS:
        for way in (command.say, *command.ways):
            yield sound_of(NAME.sub("", way)), command.does
            yield sound_of(short(NAME.sub("", way))), command.does


WAYS = list(dict.fromkeys(_all_ways()))
LEVELS = [(sound_of(name), number) for number, names in NUMBERS.items() for name in (str(number), *names)]
ENOUGH, APART = 0.74, 0.04


def volume(tries):
    # "সাউন্ড আশি" -> (80, how sure). The number itself has to be heard, not only the word before it.
    best = (None, 0.0)
    for one in tries:
        for word in map(sound_of, SOUND_WORDS):
            if one[:2] != word[:2] or SequenceMatcher(None, one[:len(word)], word).ratio() < 0.75:
                continue
            rest = one[len(word):]
            ranked = sorted(((alike(rest, name), number) for name, number in LEVELS), reverse=True)
            first, number = ranked[0]
            second = next(score for score, other in ranked if other != number)
            if len(rest) >= 2 and first >= 0.66 and first - second >= 0.12:
                best = max(best, (number, 0.8 + first / 5), key=lambda x: x[1])
    return best


def understand(heard):
    # (the command, how sure), or (None, how sure) if it is none of them, or could just as well be another one
    whole = sound_of(heard)
    # With and without what may be his name, because the ear can also swallow it
    rest = NAME.sub("", heard.strip())
    tries = {whole, sound_of(rest), sound_of(short(rest)), re.sub("^(?:বব|ব)", "", whole)} - {""}
    scores = {}
    for way, does in WAYS:
        score = max((alike(one, way) for one in tries), default=0)
        scores[does] = max(score, scores.get(does, 0))
    level, clear = volume(tries)
    if clear:
        scores[f"volume {level}"] = clear
    ranked = sorted(scores.items(), key=lambda x: -x[1])
    (does, first), (_, second) = ranked[0], ranked[1]
    sure = first >= 0.93 or first >= ENOUGH and first - second >= APART
    if does in ("shut down the pc", "restart the pc") and first < 0.8:
        sure = False  # rather once more than the wrong way round
    return (does if sure else None), first


def hints():
    # What the Bangla ear should expect, with and without his name
    said = dict.fromkeys(NAME.sub("", way) for command in COMMANDS for way in (command.say, *command.ways))
    numbers = [f"{SOUND_WORDS[0]} {name}" for names in NUMBERS.values() for name in names]
    return [one_way(line) for line in ("বব", *said, *numbers, "একটু", "করে দাও", "খুলে দাও", "চালিয়ে দাও", "বন্ধ করে দাও", "করেন", "দেন")]
