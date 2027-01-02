<p align="center"><img src="assets/bob_full.png" width="240" alt="Bob, a chef with a big moustache, holding a blue sign that says BOB"></p>

# Meet Bob

Bob is a voice assistant for Windows. Say "Bob, open YouTube" and he opens it.

He knows over 200 tasks, in English and with short Bangla commands:
- opens apps, folders and websites
- plays music and videos
- handles your windows, tabs and sound
- keeps lists, timers and reminders
- does sums, takes notes and takes screenshots

He understands you right on your PC. No account, no key.

## Install
1. Download **Bob.zip** from the [releases](../../releases/latest) and extract it.
2. Open **Bob-Setup.exe** and press Install. It needs no administrator rights.
3. Say "Bob".

Windows may warn you because I haven't signed the file. Click "More info", then "Run anyway".
On his first start he downloads 210 MB, once. That's what he needs to understand speech.

## Give him a voice
Bob comes without a voice and writes his answers. Put your sound files in the `voice` folder and he talks.

- Files named after the line, like `Yes sir.wav`, go straight in.
- Anything else goes in a subfolder: `Greetings` plays when he starts, `Done` when he finishes a task.

Put the files in the `voice` folder from the zip before you install, and the setup takes them along. Later you find the
folder under Voice > Open folder. WAV, MP3 and FLAC work, M4A doesn't. All 72 lines are in the [voice guide](voice/README.md).

Only use a voice you're allowed to use.

## Talk to him
- Say "Bob" and what you need: "Bob, open YouTube", "Bob ইউটিউব". Or press Print Screen, speak, and press it again.
- Say only "Bob" and he comes up at the bottom of your screen with his sign, and listens.
- You can type too, on the Talk page of his window. The Tasks page shows everything he can do.
- Answers that change, like the time or your list, show up in his bubble.
- Print Screen cuts him off while he talks.
- "Quit Bob", "Goodbye Bob" or Ctrl + Alt + B closes him.

**Whisper mode:** say "Bob, whisper mode" and he does everything without a sound. "Bob, talk again" ends it.

**Videos** open big, in a smaller window or in a corner. Pick one under System, or say "play ... in a window".

**Web pages** open in the browser Windows uses. You can pick another one under System.

## Bangla
Bob knows short Bangla commands, listed on the Tasks page under "বাংলা". Polite ones work too: "Bob, একটু সাউন্ড বাড়িয়ে দিন".
"Bob নামাজ কয়টায়" shows today's prayer times for your city. Choose it in his window under System.
They're worked out from the sun and follow the clock of your PC, so your mosque may differ.

If he misses "বব", press Print Screen and say the command without his name.

## Privacy
- Your microphone is only listened to on your PC. No recording is sent anywhere.
- What you search for goes to that website. "Search my screen" sends a picture of your screen to Google Lens.
- His settings, chat, lists and last recording are in the folder `data`. Don't share that folder.

## Good to know
- I've only run Bob on my own Windows 11 PC.
- His bubble shows his usual words, even if your recording says something else.
- A game in exclusive full screen covers him. Borderless is fine.
- He can't hear you while he talks.
- While he waits, only a small listener runs. The rest loads when you call him and goes away after 30 seconds.

Something doesn't work? Open an [issue](../../issues).

## Extra: the phone app
Not a requirement, just more Bob: an Android app to talk or type to him from your phone, over your home Wi-Fi.
It needs Android 10 or newer, and [Smooth Bocchita Edition v3.2](https://github.com/bocchitaa/Smooth-Bocchita-Edition/releases/latest) or newer
on the PC. Smooth lets the phone in and wakes Bob when he's closed.

1. On your phone, open the [releases](../../releases/latest), download **Bob.apk** and open it. Allow installing from your browser when Android asks.
2. On the PC, open Bob > Phone > Show a code.
3. In the app tap **Scan** and point the phone at the code. If Windows asks about the firewall, allow Smooth.

No camera? Click Copy next to the code, send it to your phone and tap **Paste** in the app. A code works once, for ten minutes.

The app is new and has only run on my own phone so far. Whoever holds your unlocked phone can give your PC commands.
You can remove a phone on the same page.

Talking in the app uses Google's speech window. If that isn't allowed to use the microphone, the app shows you where to change it.

## Build him from the code
Download the code, put the folder where it can stay and double-click **Install Bob.bat**. It needs Python 3.11 or newer.
`python setup\build.py` makes the setup. `phone app/build.sh` makes the Android app, with your own signing key.

Before you share a changed copy, run `git config core.hooksPath .githooks` once. It stops a commit that has a key or a private file in it.

The older version with a Fish Audio voice is in the branch [fish-audio](../../tree/fish-audio).

## Remove him
Windows Settings > Apps > Bob. Your voice files and screenshots stay.
If you built him from the code, use **Uninstall Bob.bat**.

## Licence
GPL-3.0. The parts of others he uses are in [NOTICE.txt](NOTICE.txt).

## A note
I have nothing against Gordon Ramsay, I love him. I would call him sir a million times to make up for this.
