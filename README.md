<p align="center"><img src="assets/bob_full.png" width="240" alt="Bob, a chef with a big moustache, holding a blue sign that says BOB"></p>

# The Bob project

Bob is a voice assistant for Windows. Say "Bob, open YouTube" and he does it, in English or with short Bangla commands.
He opens apps and folders, handles windows and sound, plays music and videos, keeps lists and reminders, does sums, and
knows over 200 tasks. What you say is turned into words on your own PC.

Free software under the GPL-3.0. The parts of others he uses are in [NOTICE.txt](NOTICE.txt).

## No API, local
**This version is better and faster.** His ears and his voice run on your PC: no voice service, no waiting, no key, no account.

He talks with sound files in the folder [voice](voice). They are not included. **[The list](voice/README.md)** there tells
which lines are greetings, which are answers, which are other replies, when he says each one, and its file name.
Put in the ones you have. A line without a file he writes in his bubble instead. Only use a voice you are allowed to use.

The [main version](../../tree/main) gets its voice from Fish Audio, with your own key.

## Install him
Download **Bob-Setup-No-API-local.exe** from the [releases](../../releases), open it, choose a folder and press Install. It needs no administrator rights.
Windows may say "Windows protected your PC", because the file is not signed: click "More info", then "Run anyway".
On the first start he downloads his ears, 210 MB, once. Put your sound files in the folder `voice` where you installed him.

Or build him from this code: Code > Download ZIP, put the folder where it can stay and double-click **Install Bob.bat**. It needs
Python 3.11 or newer from python.org and takes some minutes. `python setup\build.py` makes the setup, without your sound files.

He works alone. If Smooth Bocchita Edition is installed too, he shows up on its bar by himself.
An older Bob's settings, lists, voices and speech models are copied from %LOCALAPPDATA%\BOB once; the old files stay there.

His settings are in the folder data. Do not share that folder: your chat and lists are in it too.

## What stays private
- **Never share the folder `data`.** It holds your settings, chat, lists, notes, the last recording
  and a log of what he heard. `.gitignore` keeps it out of git.
- Your microphone is only listened to on your PC. No recording is sent anywhere.
- He needs no key and no account, and answers without the internet. What you search for goes to that website.
  "Search my screen" sends a picture of your screen to Google Lens.

Before you share a changed copy, type this once in the folder:
```
git config core.hooksPath .githooks
```
From then on `check_secrets.py` looks through every commit and stops it if there is a key or a private file in it.

## Using him
- Say "Bob" and what you need: "Bob, open YouTube", "Bob ইউটিউব". "Hey Bob" works too. Or press Print Screen, speak, press it again.
- Click him on the bar of Smooth Bocchita Edition, or the big button in his window, and talk.
- Everything he can do is on the Tasks page. He answers in his bubble. What you see at once (tabs, keys, windows,
  settings pages) he only writes, on the bar or as a notification.
- He talks with the lines in the folder `voice`. What has no line, like the time or your list, he shows in his bubble.
- Sums open in the Windows calculator.
- "Quit Bob", "Goodbye Bob" or Ctrl + Alt + B closes him completely.
- He cannot hear you while he talks. To cut him off, press Print Screen.

## Bangla
A second small model listens for the short commands on the Tasks page under "বাংলা". It only knows those commands.
If he often misses "বব", press Print Screen and say the command without his name. Hearing > Bangla commands switches it off.
Polite talk works too: "Bob, একটু সাউন্ড বাড়িয়ে দিন". These commands open pages in Edge.
"Bob নামাজ কয়টায়" opens today's prayer times for Dhaka. Those are worked out from the sun; your mosque may differ.

## Videos
System > Videos open: big, in a smaller window, or a small corner. Or say "play ... in a window". Over a game it is always the corner.
A game in exclusive full screen covers it; one in borderless full screen does not.

## Memory
At rest only a tiny listener runs. A second BOB.exe, his ears, starts when you call him and ends 30 seconds after the last
command (Hearing > Let go of his ears). Bangla makes the ears bigger while they are awake.

## He comes up when you call him
Say only "Bob", or "Bob, come up": he rises in the middle of the bottom of the screen with his sign. The sign shines
while he listens, and a speech bubble shows what you said and his answer. Click him to send him away.
Other commands, like "Bob, open YouTube", run without him coming up.
He never takes the keyboard away from your game or program. Over a game in "exclusive" full screen he cannot be seen.
Switch it off under System > Come up when I call him.

## Whisper mode
Say "Bob, whisper mode": no voice, no beeps, no notification sounds. He does everything, and only comes up for answers
you have to read, like the time or a reminder.
"Bob, whisper mode off" or "Bob, talk again" ends it. It is also under Voice and in the menu of his tray icon, and
stays on after a restart. Music and videos you ask for still play with sound.

## Chat
The Talk page keeps the last 100 commands and answers, on this PC only. "Clear" deletes them.

## Remove him
Windows Settings > Apps > Bob, or System > Remove Bob in his window. It asks if you want to keep your settings and chat. Your sound files in the folder `voice` stay.
If you built him from the code, use **Uninstall Bob.bat**. Your screenshots always stay.

## A note
I have nothing against Gordon Ramsay, I love him. I would call him sir a million times to make up for this.
