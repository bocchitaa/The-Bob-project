# Set up your own voice

Bob comes without a voice. You give him one by putting sound files in one folder. You need **no API key and no account**,
and nothing is sent anywhere. Until a line has a sound file, Bob writes it instead of saying it, so he works from the first minute.

**In short:** record a line, save it as a WAV file, give it the exact name from the lists below, put it in the folder `voice`.

## 1. Find the folder
It is called `voice` and is in the folder where you installed Bob, next to `BOB.exe`. If it is not there, make it.
If you built him from the code, it is the folder `voice` next to `bob.py`.

**All files go straight into this one folder.** Greetings, task replies and everything else sit side by side.
Do not make folders inside it: Bob does not look there. He knows what a file is for by its **name**.

```
Bob
├─ BOB.exe
└─ voice
   ├─ You say I cook you eat.wav     a greeting, when he starts
   ├─ Yes sir.wav                    when you call his name
   ├─ On it.wav                      when he starts a task
   ├─ Done.wav                       when a task is done
   └─ Playing it now.wav             when you ask for music or a video
```

## 2. Get the sound
Pick one way:

- **Record yourself.** The free program [Audacity](https://www.audacityteam.org) works well: press record, say one line, press stop.
- **Use a text-to-speech program** that can save WAV files. Type the line, save the sound.

Only use a voice you are allowed to use: your own, or one whose owner said yes.

Save **one file for each line**, as a **WAV file, 16-bit**. In Audacity: File > Export Audio, format WAV, encoding Signed 16-bit PCM.
Any sample rate is fine, mono or stereo. Silence before the first word is cut off by Bob.

## 3. Name the file
Copy the name from the column **File name** in the lists below. The rule: the words of the line, without commas, dots,
question marks and apostrophes.

| Bob's line           | Right name               | Wrong name                                        |
|----------------------|--------------------------|---------------------------------------------------|
| That's done, sir.    | `Thats done sir.wav`     | `That's done, sir.wav`                            |
| Yes, sir?            | `Yes sir.wav`            | `Yes, sir.wav`                                    |
| Right away, sir.     | `Right away sir.wav`     | `right_away_sir.wav`                              |

You may say something else in the recording, like "Yes, boss". Only the **file name** has to stay the same.

## 4. Which lines first
You do not need all 72. This order gives the most for the least work:

| Step | Lines                                                         | Files | When you hear them                         |
|------|---------------------------------------------------------------|-------|--------------------------------------------|
| 1    | [Task replies](#yes-done)                                     | 8     | All the time: a task starts or is done     |
| 2    | [His name](#when-you-call-only-his-name)                      | 3     | You say only "Bob"                         |
| 3    | [Greetings](#greetings)                                       | 5     | He starts                                  |
| 4    | [Answers](#answers-to-what-you-ask)                           | 11    | You ask him something                      |
| 5    | [Lists, timers, reminders](#lists-timers-and-reminders)       | 14    | You use those                              |
| 6    | [Notes, pictures, windows, videos](#notes-pictures-windows-and-videos) | 16 | You use those                        |
| 7    | [When it does not work](#when-it-does-not-work)               | 11    | Something is missing or went wrong         |
| 8    | [Goodbye](#goodbye)                                           | 4     | You close him or shut down the PC          |

Do a whole group at once if you can. Bob picks one of several lines there, and the ones without a file he only writes.
Answers that are different each time, like the time or a sum, have no file. He shows them and says "Here it is."

## 5. Try it
1. Put `Screenshot taken.wav` in the folder. You do not have to restart Bob.
2. Say "Bob, take a screenshot".
3. You hear your file. Now add the others.

## If you do not hear it
- **The name is a little different.** Copy it from the list again. No comma, no apostrophe, no `_`.
- **The name ends in `.wav.wav`.** Windows can hide the ending. In Explorer turn on View > Show > File name extensions.
- **It is an MP3 or M4A.** Changing the ending does not help. Open it in Audacity and export it as WAV.
- **It is not 16-bit.** Export it again as Signed 16-bit PCM.
- **It is in a folder inside `voice`.** Move it up into `voice` itself.
- **Bob is silent.** Say "Bob, talk again". That also ends whisper mode. Then look at the volume on the page Voice in his window and press Test: it plays `Done.wav`.
- **He only writes this one.** For some tasks you see the result at once, like switching tabs or windows. There he never talks.

Git leaves WAV files out, so your voice is not shared by accident.

# All 72 lines

## Greetings
He says one of these when he starts. They take turns.

| File name                                | What to say                            | When he says it                        |
|------------------------------------------|----------------------------------------|----------------------------------------|
| You say I cook you eat.wav               | You say, I cook, you eat.              | Any time                               |
| Your Bob is ready for bobbing sir.wav    | Your Bob is ready for bobbing, sir.    | Any time                               |
| Bob is ready for baking sir.wav          | Bob is ready for baking, sir.          | 5 in the morning to 5 in the afternoon |
| What are you trying to do midday sir.wav | What are you trying to do midday, sir? | 11 to 2, around noon                   |
| I hope you had a good day sir.wav        | I hope you had a good day, sir.        | 5 to 10 in the evening                 |

## When you call only his name
You say "Bob", he picks one of these and listens.

| File name        | What to say    | When he says it     |
|------------------|----------------|---------------------|
| Yes.wav          | Yes?           | You said only "Bob" |
| Yes sir.wav      | Yes, sir?      | You said only "Bob" |
| Im listening.wav | I'm listening. | You said only "Bob" |

## Yes, done
The replies you hear most. He picks one from each group.

| File name               | What to say           | When he says it                |
|-------------------------|-----------------------|--------------------------------|
| Done.wav                | Done.                 | The job is done                |
| Got it.wav              | Got it.               | The job is done                |
| Thats done sir.wav      | That's done, sir.     | The job is done                |
| On it.wav               | On it.                | He is starting on it           |
| Sure.wav                | Sure.                 | He is starting on it           |
| Right away sir.wav      | Right away, sir.      | He is starting on it           |
| Playing it now.wav      | Playing it now.       | You asked for music or a video |
| Coming right up sir.wav | Coming right up, sir. | You asked for music or a video |

## Answers to what you ask

| File name                               | What to say                            | When he says it                                            |
|-----------------------------------------|----------------------------------------|------------------------------------------------------------|
| Here it is.wav                          | Here it is.                            | He shows the time, the date, a sum, your list or a picture |
| Yes the internet works.wav              | Yes, the internet works.               | "Is the internet working?" Yes                             |
| No there is no internet right now.wav   | No, there is no internet right now.    | "Is the internet working?" No                              |
| There is no text on the clipboard.wav   | There is no text on the clipboard.     | "Read the clipboard", but nothing is copied                |
| This is the top sir.wav                 | This is the top, sir.                  | "Go up" in a folder, but there is no higher one            |
| What do you want to ask.wav             | What do you want to ask?               | "Get Claude here": he waits for your question              |
| Its copied Paste it and press enter.wav | It's copied. Paste it and press enter. | Your question is copied for Claude                         |
| What volume would you like sir.wav      | What volume would you like, sir?       | You did not say how loud                                   |
| Sorry say that again.wav                | Sorry, say that again?                 | He did not understand you                                  |
| I didnt catch the numbers.wav           | I didn't catch the numbers.            | A sum without clear numbers                                |
| Its not possible for me sir.wav         | It's not possible for me, sir.         | A sum divided by zero                                      |

## Lists, timers and reminders

| File name                            | What to say                        | When he says it                                |
|--------------------------------------|------------------------------------|------------------------------------------------|
| Its on your list.wav                 | It's on your list.                 | Something is put on your list                  |
| Crossed off.wav                      | Crossed off.                       | Something is taken off it                      |
| Your list is clean sir.wav           | Your list is clean, sir.           | The whole list is cleared                      |
| Your list is empty sir.wav           | Your list is empty, sir.           | You ask for the list, it is empty              |
| That one is not on your list sir.wav | That one is not on your list, sir. | You cross off something that is not on it      |
| The timer is running.wav             | The timer is running.              | A timer is set                                 |
| Your time is up sir.wav              | Your time is up, sir.              | The timer is over                              |
| I will remind you sir.wav            | I will remind you, sir.            | A reminder is set                              |
| Sir a reminder.wav                   | Sir, a reminder.                   | It is time for a reminder. He shows your words |
| Nothing is waiting sir.wav           | Nothing is waiting, sir.           | No timer and no reminder is set                |
| Cancelled.wav                        | Cancelled.                         | A timer, a reminder or a shutdown is cancelled |
| I didnt catch the time sir.wav       | I didn't catch the time, sir.      | He did not understand the time                 |
| The stopwatch is running.wav         | The stopwatch is running.          | The stopwatch starts                           |
| The stopwatch is not running sir.wav | The stopwatch is not running, sir. | You ask for the stopwatch, it is off           |

## Notes, pictures, windows and videos

| File name                                                 | What to say                                               | When he says it                                     |
|-----------------------------------------------------------|-----------------------------------------------------------|-----------------------------------------------------|
| Noted.wav                                                 | Noted.                                                    | A note is written                                   |
| There are no notes yet.wav                                | There are no notes yet.                                   | You ask for notes, there are none                   |
| Forgotten.wav                                             | Forgotten.                                                | Your last note is deleted                           |
| Screenshot taken.wav                                      | Screenshot taken.                                         | A screenshot is taken                               |
| There is no screenshot yet.wav                            | There is no screenshot yet.                               | You ask for the last screenshot, there is none      |
| Google Lens is looking at it sir.wav                      | Google Lens is looking at it, sir.                        | "Search my screen"                                  |
| The folder is ready.wav                                   | The folder is ready.                                      | A new folder is made                                |
| That one is already there.wav                             | That one is already there.                                | That folder is there already                        |
| It can run something so I only show it You decide sir.wav | It can run something, so I only show it. You decide, sir. | The file could be a program, so he does not open it |
| Closed.wav                                                | Closed.                                                   | A window or program is closed                       |
| Stopped.wav                                               | Stopped.                                                  | The music or video is stopped                       |
| Picture in picture.wav                                    | Picture in picture.                                       | The video goes to a small window                    |
| Picture in picture off.wav                                | Picture in picture off.                                   | The small window is over                            |
| Moved.wav                                                 | Moved.                                                    | The small video is moved                            |
| The sound is back.wav                                     | The sound is back.                                        | The sound is on again                               |
| Alright.wav                                               | Alright.                                                  | You call off the question for Claude                |

## When it does not work

| File name                               | What to say                            | When he says it                              |
|-----------------------------------------|----------------------------------------|----------------------------------------------|
| That didnt work sorry.wav               | That didn't work, sorry.               | Something went wrong                         |
| This PC doesnt let me do that sir.wav   | This PC doesn't let me do that, sir.   | The PC does not allow it                     |
| I cant find that folder sir.wav         | I can't find that folder, sir.         | Folder not found                             |
| I cant find that file sir.wav           | I can't find that file, sir.           | File not found                               |
| I cant find that app sir.wav            | I can't find that app, sir.            | App not found                                |
| There is no window for that sir.wav     | There is no window for that, sir.      | No window to work with                       |
| I cant see that one open sir.wav        | I can't see that one open, sir.        | You want to close something that is not open |
| I cant close that one sir.wav           | I can't close that one, sir.           | It can not be closed                         |
| Nothing of mine is playing sir.wav      | Nothing of mine is playing, sir.       | No video of his is playing                   |
| Nothing is playing in the browser.wav   | Nothing is playing in the browser.     | Nothing plays in the browser                 |
| I dont have your games location yet.wav | I don't have your game's location yet. | He does not know where your game is          |

## Goodbye

| File name                                            | What to say                                         | When he says it                         |
|------------------------------------------------------|-----------------------------------------------------|-----------------------------------------|
| Goodbye sir.wav                                      | Goodbye, sir.                                       | "Quit Bob"                              |
| Good night sir.wav                                   | Good night, sir.                                    | "Good night, Bob"                       |
| In one minute sir Say cancel shutdown to stop it.wav | In one minute, sir. Say cancel shutdown to stop it. | The PC will shut down or restart        |
| Nothing was planned sir.wav                          | Nothing was planned, sir.                           | You cancel a shutdown, none was planned |
